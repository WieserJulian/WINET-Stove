# WiNET Pellet Stove (Home Assistant)

Local-polling integration for WiNET pellet stoves (15 s interval).

## Install
HACS: ⋮ → Custom repositories → add `https://github.com/WieserJulian/WINET-Stove`, category *Integration* → download → restart HA → Settings › Devices & services › Add Integration › "WiNET".

Manual: copy `custom_components/winet` to `/config/custom_components/`, restart.

## Entities
- Climate: off/heat, room temperature, setpoint (7–40 °C)
- Sensors: status, alarm code, room temperature
- Number: power level 1–5

Note: the stove's on/off is a *toggle* command. The integration only sends it when the current status requires it (on only if OFF; off only while igniting/running/stand-by).
