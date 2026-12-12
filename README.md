# WiNET Pellet Stove for Home Assistant

[![Validate](https://github.com/WieserJulian/WINET-Stove/actions/workflows/validate.yml/badge.svg)](https://github.com/WieserJulian/WINET-Stove/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)

A small custom integration that controls a pellet stove with a **WiNET Wi-Fi module** (the one with the `http://<stove-ip>/management.html` web page) from Home Assistant. It talks to the stove directly over your local network. It needs no cloud, no account and no extra Python packages.

It was built and tested against a WiNET module that reports **model 5 ("AIR")**. Other WiNET models probably work too, because they share the same web interface, but they may expose a different set of values (see [Limitations](#limitations)).

---

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Entities](#entities)
- [How it works](#how-it-works)
  - [Architecture](#architecture)
  - [The WiNET local API](#the-winet-local-api)
  - [Register map](#register-map)
  - [Stove status codes](#stove-status-codes)
  - [Alarm codes](#alarm-codes)
  - [On/off is a toggle](#onoff-is-a-toggle)
- [Automation examples](#automation-examples)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Project layout](#project-layout)
- [Development](#development)
- [License](#license)

---

## Features

- Turn the stove **on and off** from a thermostat card.
- Read the **room temperature** and set the **target temperature** (7–40 °C).
- Set the **power level** (1–5).
- See the **stove status** in plain text (OFF, IGNITION, WORK, FINAL CLEANING, …) and the **alarm code**.
- Set it up in the UI (config flow): you only enter the stove's IP address.
- Local polling every 15 seconds.

## Requirements

- Home Assistant **2024.8.0** or newer.
- A pellet stove with a WiNET Wi-Fi module on the same network as Home Assistant.
- The stove's IP address. Check that `http://<stove-ip>/management.html` opens in a browser.

> **Tip:** Give the stove a fixed IP address (a DHCP reservation in your router). If its address changes, Home Assistant can no longer reach it.

## Installation

### Option A: HACS (recommended)

1. Open **HACS** in Home Assistant.
2. Click the **⋮** menu (top right) → **Custom repositories**.
3. Enter `https://github.com/WieserJulian/WINET-Stove`, choose the type **Integration**, then click **Add**.
4. Search for **WiNET Pellet Stove** in HACS and click **Download**.
5. **Restart Home Assistant.**

### Option B: Manual

1. Download this repository (Code → Download ZIP).
2. Copy the folder `custom_components/winet` into your Home Assistant config folder, so you end up with `/config/custom_components/winet/manifest.json`.
3. **Restart Home Assistant.**

## Configuration

1. Go to **Settings → Devices & services → Add Integration**.
2. Search for **WiNET**.
3. Enter the stove's **IP address** (for example `192.168.1.126`) and submit.

The integration reads the stove once to check the connection. If that fails, you see *"Failed to connect"*. Check the IP address and that the stove's web page opens. Each IP address can only be added once.

After setup you get one device called **Pellet Stove** with the entities below.

## Entities

Entity IDs depend on your language and naming, but by default they are:

| Entity | Type | What it does |
|---|---|---|
| `climate.pellet_stove` | Climate | On/off (`heat` / `off`), current room temperature, target temperature 7–40 °C in 1 °C steps |
| `number.pellet_stove_power_level` | Number (slider) | Power level 1–5 |
| `sensor.pellet_stove_status` | Sensor | Status as text, e.g. `WORK` (see [status codes](#stove-status-codes)) |
| `sensor.pellet_stove_alarm_code` | Sensor | Raw alarm code, `0` = no alarm (see [alarm codes](#alarm-codes)) |
| `sensor.pellet_stove_room_temperature` | Sensor | Room temperature in °C (handy for history graphs and statistics) |

The climate entity also reports an **HVAC action**:

| Stove status | `hvac_mode` | `hvac_action` |
|---|---|---|
| 0 (OFF) | `off` | `off` |
| 6 (final cleaning), 7 (stand-by) | `heat` | `idle` |
| anything else | `heat` | `heating` |

---

## How it works

### Architecture

```
┌──────────────────────── Home Assistant ────────────────────────┐
│                                                                 │
│  climate / sensor / number entities  (climate.py, sensor.py,   │
│              ▲                         number.py)               │
│              │ read data / call write() & toggle()              │
│  WinetCoordinator  (__init__.py) ── polls every 15 s            │
│              │                                                  │
│  WinetApi + decode()  (api.py) ── plain aiohttp, no HA imports  │
└──────────────┼──────────────────────────────────────────────────┘
               │ HTTP POST (form-encoded), JSON responses
               ▼
     WiNET module  http://<stove-ip>/ajax/...
```

1. **`api.py`** is the actual client. It sends HTTP requests to the stove and turns the raw register values into readable numbers (`decode()`). It imports nothing from Home Assistant, so you can test it on its own.
2. **`__init__.py`** creates a `DataUpdateCoordinator`. Every 15 seconds it asks the stove for all values and shares the result with every entity, so the stove gets one set of requests per cycle no matter how many entities you have. If the stove does not answer, all entities become *unavailable* until it answers again.
3. **The entity files** (`climate.py`, `sensor.py`, `number.py`) only read from the coordinator's data. When you change something, they call `write()` or `toggle()` on the coordinator. That sends the command and then refreshes right away, so the UI updates without waiting for the next poll.
4. **`config_flow.py`** shows the IP address form and checks the connection before it saves the entry.

### The WiNET local API

The WiNET web page (`management.html` + `management.js`) talks to the module with a few HTTP endpoints. This integration uses the same ones. All requests are `POST` with an `application/x-www-form-urlencoded` body. The answers are JSON.

#### Read values

```http
POST /ajax/get-registers
key=020&category=2
```

Example response:

```json
{
  "params": [[0, 43], [2, 4], [3, 0], [50, 25], [51, 3], [199, 0]],
  "cat": 2,
  "signal": 2,
  "model": 5,
  "stoveName": "AIR",
  "name": "NO NAME",
  "ssid": "MyWiFi",
  "inetTime": [2026, 12, 12, 8, 58, 0, 0, 6]
}
```

`params` is a list of `[register, raw value]` pairs. The `category` decides which registers come back, so the integration asks for categories `0`, `1` and `2` and merges the results.

You can try it yourself:

```bash
curl -X POST --data 'key=020&category=2' http://192.168.1.126/ajax/get-registers
```

#### Write a register

```http
POST /ajax/set-register
key=002&memory=1&regId=50&value=22
```

This example sets register 50 (room set point) to 22 °C. `memory=1` is the settings memory that the web page also uses for set points.

#### Turn on / off

```http
POST /ajax/get-registers
key=022
```

This is the same request the power button on the web page sends. **It toggles the stove** (see [On/off is a toggle](#onoff-is-a-toggle)).

### Register map

The registers used by this integration on model 5:

| Register | Meaning | Conversion | Example |
|---|---|---|---|
| 0 | Room temperature | raw × 0.5 °C | 43 → 21.5 °C |
| 2 | Stove status | see table below | 4 → WORK |
| 3 | Alarm code | raw | 0 → no alarm |
| 50 | Room set point | raw °C (7–40) | 25 → 25 °C |
| 51 | Power set | raw (1–5) | 3 → power 3 |

The code also decodes registers 4 (smoke temperature, raw + 30 °C), 8 (extractor speed, raw × 10 + 250 rpm) and 10 (real power), because other WiNET models report them. The model 5 test stove never sent them, so they get no sensors.

### Stove status codes

| Code | Status |
|---|---|
| 0 | OFF |
| 1, 2 | FLAME WAITING |
| 3 | IGNITION |
| 4 | WORK |
| 5 | BRAZIER CLEANING |
| 6 | FINAL CLEANING (shutting down) |
| 7 | STAND-BY |
| 8 | ALARM |
| 9 | ALARM MEMORY |

Any other value shows as `UNKNOWN <code>`.

### Alarm codes

The alarm sensor shows the raw number. The WiNET page reads it as bit flags (the first matching bit wins):

| Value / bit | Meaning |
|---|---|
| 0 | No alarm |
| 1 | Smoke (fume) probe fault |
| 2 | Smoke overtemperature |
| 4 | Extractor fault |
| 8 | Ignition failed |
| 16 | Pellets exhausted |
| 32 | Missing depression (draft) |
| 64 | Thermal safety |
| 255 | Blackout (power loss) |

### On/off is a toggle

The WiNET module has **no separate "on" and "off" commands**, only one command that flips the state. Sending it twice turns the stove on and then off again. To stay safe, the integration checks the current status first:

- **Turn on** sends the toggle **only if the status is 0 (OFF)**.
- **Turn off** sends the toggle **only if the status is 1, 2, 3, 4, 5 or 7** (flame waiting, ignition, work, brazier cleaning, stand-by).
- In **6 (final cleaning)** the stove is already shutting down, and in **8/9 (alarm)** it can't be started. Here both commands do nothing.

The status is at most 15 seconds old. If you switch the stove at the stove itself and then right away in Home Assistant, give it one poll cycle first.

---

## Automation examples

**Turn the stove on at 06:00 on weekdays:**

```yaml
automation:
  - alias: "Pellet stove morning start"
    triggers:
      - trigger: time
        at: "06:00:00"
    conditions:
      - condition: time
        weekday: [mon, tue, wed, thu, fri]
    actions:
      - action: climate.turn_on
        target:
          entity_id: climate.pellet_stove
```

**Notify when the stove reports an alarm:**

```yaml
automation:
  - alias: "Pellet stove alarm"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.pellet_stove_alarm_code
        above: 0
    actions:
      - action: notify.notify
        data:
          message: "Pellet stove alarm: code {{ states('sensor.pellet_stove_alarm_code') }}"
```

**Set temperature and power together:**

```yaml
actions:
  - action: climate.set_temperature
    target:
      entity_id: climate.pellet_stove
    data:
      temperature: 22
  - action: number.set_value
    target:
      entity_id: number.pellet_stove_power_level
    data:
      value: 3
```

## Troubleshooting

| Problem | What to check |
|---|---|
| "Failed to connect" during setup | Does `http://<ip>/management.html` open in a browser? Is Home Assistant on the same network/VLAN? |
| Entities are *unavailable* | The stove is off the network or changed its IP address. Set a DHCP reservation. To change the IP, delete the integration and add it again. |
| Turning on/off does nothing | Look at the status sensor. In FINAL CLEANING or ALARM the command is skipped on purpose. |
| Values lag behind the stove display | Expected: the stove is polled every 15 s. |

Debug logging, in `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.winet: debug
```

## Limitations

- Tested only with **WiNET model 5 ("AIR")**. Other models may use a different scale for some registers (the WiNET page itself sets the room set point to 0.5 °C steps on some models).
- No chrono/schedule editing, no technician parameters, no TSense sensors. Use Home Assistant automations instead of the stove's chrono.
- The web page's "technician login" is not used. Only the normal user values are read and written.
- On/off can only toggle (see above).

## Project layout

```
.
├── custom_components/winet/
│   ├── __init__.py         # coordinator, base entity, setup/unload
│   ├── api.py              # HTTP client + decode() (no HA dependency)
│   ├── climate.py          # on/off + temperatures
│   ├── sensor.py           # status, alarm, room temperature
│   ├── number.py           # power level
│   ├── config_flow.py      # UI setup (IP address)
│   ├── manifest.json
│   ├── strings.json
│   ├── translations/en.json
│   └── brand/icon.png      # integration icon
├── .github/workflows/validate.yml   # HACS + hassfest checks
├── hacs.json
├── LICENSE
└── README.md
```

## Development

The API client has no Home Assistant dependency, so you can test it from a plain Python environment:

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install aiohttp
python3 - <<'EOF'
import asyncio, importlib.util
spec = importlib.util.spec_from_file_location("api", "custom_components/winet/api.py")
api = importlib.util.module_from_spec(spec); spec.loader.exec_module(api)
print(asyncio.run(api.WinetApi("192.168.1.126").get_data()))   # read-only
EOF
```

Every push runs the **HACS action** and **hassfest** on GitHub (`.github/workflows/validate.yml`).

> ⚠️ Be careful with `set_register()` and `toggle()` while testing: they control a real heating appliance.

## License

[MIT](LICENSE)
