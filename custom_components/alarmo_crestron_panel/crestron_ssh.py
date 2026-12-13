"""Async SSH controller for Crestron TSW-x60 and TSW-x70 panels."""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass

_LOGGER = logging.getLogger(__name__)


def _import_asyncssh():  # type: ignore[no-untyped-def]
    import asyncssh

    return asyncssh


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
        self._asyncssh: object | None = None
        self.last_error: str | None = None

    async def _get_asyncssh(self):  # type: ignore[no-untyped-def]
        if self._asyncssh is None:
            self._asyncssh = await asyncio.to_thread(_import_asyncssh)
        return self._asyncssh

    async def run_commands(self, commands: list[str]) -> bool:
        """Run one or more Crestron console commands over SSH."""
        if not self.config.host:
            return False

        try:
            asyncssh = await self._get_asyncssh()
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
                        res = await asyncio.wait_for(conn.run(cmd, check=False), timeout=6)
                        if res.exit_status not in (0, None) or (res.stderr or "").strip():
                            _LOGGER.warning(
                                "Crestron SSH command %r on %s returned exit=%s stdout=%r stderr=%r",
                                cmd,
                                self.config.host,
                                res.exit_status,
                                (res.stdout or "").strip(),
                                (res.stderr or "").strip(),
                            )
                return True
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning(
                    "Crestron SSH command failed on %s: %s: %s",
                    self.config.host,
                    type(err).__name__,
                    err,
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
        cmds: list[str] = []
        for color, digital_join, val in (
            ("RED", 30025, r),
            ("GREEN", 30026, g),
            ("BLUE", 30027, b),
        ):
            if val > 0:
                cmds.append(f"LEDBAR {color} BRIGHT {val}")
                cmds.append(f"setdigitaljoin {digital_join} 1")
            else:
                cmds.append(f"setdigitaljoin {digital_join} 0")
        return await self.run_commands(cmds)

    async def enable_lightbar_usb(self) -> bool:
        """Ensure PoE+ and USB power are enabled; reboot once if PoE+ was off."""
        if not self.config.host:
            return False
        try:
            asyncssh = await self._get_asyncssh()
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
                    poe_res = await asyncio.wait_for(conn.run("poeplus", check=False), timeout=6)
                    poe_out = (poe_res.stdout or "").lower()
                    poe_is_off = bool(
                        re.search(r"\b(off|disabled)\b", poe_out)
                        and not re.search(r"\b(on|enabled)\b", poe_out)
                    )
                    await asyncio.wait_for(conn.run("poeplus on", check=False), timeout=6)
                    await asyncio.wait_for(conn.run("usbpower on", check=False), timeout=6)
                    if poe_is_off:
                        _LOGGER.info(
                            "PoE+ was disabled on %s; enabled PoE+ and rebooting panel to apply USB lightbar power",
                            self.config.host,
                        )
                        await asyncio.wait_for(conn.run("reboot", check=False), timeout=6)
                return True
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning(
                    "Failed to enable lightbar USB power on %s: %s: %s",
                    self.config.host,
                    type(err).__name__,
                    err,
                )
                return False

    async def get_wifi_status(self) -> bool | None:
        """Return True if panel Wi-Fi is connected, False if enabled/disconnected, None if wired."""
        if not self.config.host:
            return None
        try:
            asyncssh = await self._get_asyncssh()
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

    async def get_model(self) -> str | None:
        """Query the Crestron panel model (e.g. TSW-760, TSS-760, TSW-1070) via SSH."""
        if not self.config.host:
            return None
        try:
            asyncssh = await self._get_asyncssh()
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
                    for cmd in ("VER", "MODEL"):
                        res = await asyncio.wait_for(conn.run(cmd, check=False), timeout=5)
                        out = res.stdout or ""
                        match = re.search(r"\b(TS[SW]-\d{3,4}(?:-[A-Z0-9]+)?)\b", out, re.IGNORECASE)
                        if match:
                            return match.group(1).upper()
                    return None
            except Exception:  # noqa: BLE001
                return None

    async def provision_user_project(self, zip_bytes: bytes) -> bool:
        """Upload a minimal UserProject redirect archive via SFTP and load it."""
        self.last_error = None
        if not self.config.host:
            self.last_error = "Panel IP/host is not configured"
            _LOGGER.warning("Cannot provision Crestron panel: %s", self.last_error)
            return False

        try:
            asyncssh = await self._get_asyncssh()
        except ImportError as err:
            self.last_error = f"asyncssh is not installed: {err}"
            _LOGGER.warning("Cannot provision Crestron panel: %s", self.last_error)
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
                _LOGGER.info(
                    "Provisioning Crestron UserProject on %s:%s (%d bytes)",
                    self.config.host,
                    self.config.port,
                    len(zip_bytes),
                )
                async with asyncssh.connect(**connect_kwargs) as conn:  # type: ignore[arg-type]
                    async with conn.start_sftp_client() as sftp:
                        async with sftp.open("/display/alarmo_panel.ch5z", "wb") as remote_file:
                            await remote_file.write(zip_bytes)
                    for cmd in (
                        "APPMODE DISABLE",
                        "BROWSERCACHE OFF",
                        "PROJECTLOAD",
                    ):
                        res = await asyncio.wait_for(conn.run(cmd, check=False), timeout=10)
                        out = (res.stdout or "").strip()
                        err_out = (res.stderr or "").strip()
                        _LOGGER.info(
                            "Crestron %s -> %s (exit=%s, stdout=%r, stderr=%r)",
                            self.config.host,
                            cmd,
                            res.exit_status,
                            out,
                            err_out,
                        )
                return True
            except Exception as err:  # noqa: BLE001
                self.last_error = f"{type(err).__name__}: {err}"
                _LOGGER.warning(
                    "Failed to provision Crestron UserProject on %s: %s",
                    self.config.host,
                    self.last_error,
                )
                return False
