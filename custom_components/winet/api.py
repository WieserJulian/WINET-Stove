"""WiNET stove client. No Home Assistant imports."""
import aiohttp

STATUS = {0: "OFF", 1: "FLAME WAITING", 2: "FLAME WAITING", 3: "IGNITION", 4: "WORK",
          5: "BRAZIER CLEANING", 6: "FINAL CLEANING", 7: "STAND-BY", 8: "ALARM",
          9: "ALARM MEMORY"}


def decode(params: dict) -> dict:
    g = params.get
    status = g(2)
    smoke, fan = g(4), g(8)
    return {
        "room_temp": g(0) * 0.5 if g(0) is not None else None,
        "status": status,
        "status_name": None if status is None else STATUS.get(status, f"UNKNOWN {status}"),
        "alarm": g(3),
        "smoke_temp": smoke + 30 if smoke else None,
        "fan_rpm": None if fan is None else (fan * 10 + 250 if fan else 0),
        "real_power": g(10),
        "setpoint": g(50),
        "power_set": g(51),
    }


class WinetApi:
    def __init__(self, host: str, session: aiohttp.ClientSession | None = None):
        self.base = f"http://{host}"
        self._session = session
        self._timeout = aiohttp.ClientTimeout(total=10)

    async def _post(self, path: str, body: str) -> dict:
        s = self._session or aiohttp.ClientSession()
        try:
            async with s.post(
                self.base + path, data=body, timeout=self._timeout,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            ) as r:
                r.raise_for_status()
                return await r.json(content_type=None)
        finally:
            if not self._session:
                await s.close()

    async def get_data(self) -> dict:
        regs, meta = {}, {}
        for cat in (0, 1, 2):
            d = await self._post("/ajax/get-registers", f"key=020&category={cat}")
            for reg, raw in d.get("params", []):
                regs[int(reg)] = raw
            for k in ("model", "stoveName", "signal"):
                if k in d:
                    meta[k] = d[k]
        return {**decode(regs), **meta, "regs": regs}

    async def set_register(self, reg: int, value: int) -> None:
        await self._post("/ajax/set-register", f"key=002&memory=1&regId={reg}&value={int(value)}")

    async def toggle(self) -> None:
        """Stove on/off is a TOGGLE."""
        await self._post("/ajax/get-registers", "key=022")
