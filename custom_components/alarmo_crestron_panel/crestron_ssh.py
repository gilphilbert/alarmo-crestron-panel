"""Async SSH controller for Crestron TSW-x60 and TSW-x70 panels."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class CrestronSshConfig:
    """Connection parameters for a Crestron TSW panel."""

    host: str
    port: int = 22
    username: str = "crestron"
    password: str = ""
    private_key: str = ""


class CrestronSshClient:
    """Executes Crestron Text Console commands over SSH."""

    def __init__(self, config: CrestronSshConfig) -> None:
        self.config = config
        self._lock = asyncio.Lock()

    async def run_commands(self, commands: list[str]) -> bool:
        """Run one or more Crestron console commands over SSH."""
        if not self.config.host:
            return False

        try:
            import asyncssh
        except ImportError:
            _LOGGER.warning("asyncssh is not installed; skipping SSH command")
            return False

        connect_kwargs: dict[str, object] = {
            "host": self.config.host,
            "port": self.config.port,
            "username": self.config.username,
            "known_hosts": None,
            "login_timeout": 8,
        }
        if self.config.private_key.strip():
            connect_kwargs["client_keys"] = [asyncssh.import_private_key(self.config.private_key)]
        if self.config.password:
            connect_kwargs["password"] = self.config.password

        async with self._lock:
            try:
                async with asyncssh.connect(**connect_kwargs) as conn:  # type: ignore[arg-type]
                    for cmd in commands:
                        await asyncio.wait_for(conn.run(cmd, check=False), timeout=6)
                return True
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug(
                    "Crestron SSH command failed on %s: %s", self.config.host, err
                )
                return False

    async def set_brightness(self, percent: int) -> bool:
        """Set panel LCD brightness (1-100) with auto-brightness disabled."""
        clamped = max(1, min(100, int(percent)))
        return await self.run_commands(
            [
                "AUTOBRIGHTNESS LCDOFF",
                f"BRIGHTNESS {clamped}",
            ]
        )

    async def set_standby(self, standby: bool) -> bool:
        """Put panel display into standby or wake it."""
        cmd = "STANDBY on" if standby else "STANDBY off"
        return await self.run_commands([cmd])

    async def open_url(self, url: str) -> bool:
        """Open a URL in the Crestron kiosk browser."""
        return await self.run_commands([f"BROWSEROPEN {url}"])

    async def set_lightbar_rgb(self, red: int, green: int, blue: int) -> bool:
        """Set TSW-760-LB / 770-LB USB light bar RGB intensities (0-100)."""
        r = max(0, min(100, int(red)))
        g = max(0, min(100, int(green)))
        b = max(0, min(100, int(blue)))
        if r == 0 and g == 0 and b == 0:
            return await self.run_commands(["LEDBAR OFF"])
        cmds: list[str] = []
        if r > 0:
            cmds.append(f"LEDBAR RED BRIGHT {r}")
        if g > 0:
            cmds.append(f"LEDBAR GREEN BRIGHT {g}")
        if b > 0:
            cmds.append(f"LEDBAR BLUE BRIGHT {b}")
        return await self.run_commands(cmds)

    async def enable_lightbar_usb(self) -> bool:
        """Ensure PoE+ and USB power are enabled for the attached light bar."""
        return await self.run_commands(["poeplus on", "usbpower on"])

    async def get_wifi_status(self) -> bool | None:
        """Return True if panel Wi-Fi is connected, False if enabled/disconnected, None if wired."""
        if not self.config.host:
            return None
        try:
            import asyncssh
        except ImportError:
            return None

        connect_kwargs: dict[str, object] = {
            "host": self.config.host,
            "port": self.config.port,
            "username": self.config.username,
            "known_hosts": None,
            "login_timeout": 6,
        }
        if self.config.private_key.strip():
            connect_kwargs["client_keys"] = [asyncssh.import_private_key(self.config.private_key)]
        if self.config.password:
            connect_kwargs["password"] = self.config.password

        async with self._lock:
            try:
                async with asyncssh.connect(**connect_kwargs) as conn:  # type: ignore[arg-type]
                    res = await asyncio.wait_for(conn.run("WIFISTATUS", check=False), timeout=5)
                    out = (res.stdout or "").lower()
                    if "connected" in out and "disconnected" not in out:
                        return True
                    if "disconnected" in out or "enabled" in out:
                        return False
                    return None
            except Exception:  # noqa: BLE001
                return None

    async def provision_user_project(self, zip_bytes: bytes) -> bool:
        """Upload a minimal UserProject redirect archive via SFTP and load it."""
        if not self.config.host:
            return False

        try:
            import asyncssh
        except ImportError:
            return False

        connect_kwargs: dict[str, object] = {
            "host": self.config.host,
            "port": self.config.port,
            "username": self.config.username,
            "known_hosts": None,
            "login_timeout": 8,
        }
        if self.config.private_key.strip():
            connect_kwargs["client_keys"] = [asyncssh.import_private_key(self.config.private_key)]
        if self.config.password:
            connect_kwargs["password"] = self.config.password

        async with self._lock:
            try:
                async with asyncssh.connect(**connect_kwargs) as conn:  # type: ignore[arg-type]
                    async with conn.start_sftp_client() as sftp:
                        async with sftp.open("/display/alarmo_panel.ch5z", "wb") as remote_file:
                            await remote_file.write(zip_bytes)
                    for cmd in (
                        "APPMODE UserProject",
                        "BROWSERCACHE OFF",
                        "PROJECTLOAD",
                    ):
                        await asyncio.wait_for(conn.run(cmd, check=False), timeout=8)
                return True
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning(
                    "Failed to provision Crestron UserProject on %s: %s",
                    self.config.host,
                    err,
                )
                return False
