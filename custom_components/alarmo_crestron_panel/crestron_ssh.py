"""Async SSH controller for Crestron TSW-x60, TSW-x70, and TSS panels."""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Any

_LOGGER = logging.getLogger(__name__)


def _import_asyncssh() -> Any:
    import asyncssh

    return asyncssh


async def _read_until_prompt(reader: Any, timeout: float = 4.0) -> str:
    """Read from Crestron interactive Text Console until a '>' prompt or timeout."""
    buf = ""
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        rem = deadline - asyncio.get_running_loop().time()
        if rem <= 0:
            return buf
        try:
            chunk = await asyncio.wait_for(reader.read(4096), timeout=rem)
        except asyncio.TimeoutError:
            return buf
        if not chunk:
            return buf
        buf += chunk
        if buf.rstrip().endswith(">"):
            return buf


@dataclass(slots=True)
class CrestronSshConfig:
    """Connection parameters for a Crestron touch panel."""

    host: str
    port: int = 22
    username: str = "crestron"
    password: str = ""
    private_key: str = ""


class CrestronSshClient:
    """Executes Crestron Text Console commands over an interactive SSH shell."""

    def __init__(self, config: CrestronSshConfig) -> None:
        self.config = config
        self._lock = asyncio.Lock()
        self._asyncssh: Any | None = None
        self._conn: Any | None = None
        self._proc: Any | None = None
        self._connected_target: tuple[str, int, str] | None = None
        self.last_error: str | None = None

    async def _get_asyncssh(self) -> Any:
        if self._asyncssh is None:
            self._asyncssh = await asyncio.to_thread(_import_asyncssh)
        return self._asyncssh

    def _build_connect_kwargs(self, asyncssh: Any, login_timeout: float = 8.0) -> dict[str, Any]:
        connect_kwargs: dict[str, Any] = {
            "host": self.config.host,
            "port": self.config.port,
            "username": self.config.username,
            "known_hosts": None,
            "login_timeout": login_timeout,
            "keepalive_interval": 20,
            "keepalive_count_max": 3,
        }
        if self.config.private_key.strip():
            connect_kwargs["client_keys"] = [asyncssh.import_private_key(self.config.private_key)]
        if self.config.password:
            connect_kwargs["password"] = self.config.password
        return connect_kwargs

    async def _close_session_locked(self) -> None:
        proc = self._proc
        conn = self._conn
        self._proc = None
        self._conn = None
        self._connected_target = None
        if proc is not None:
            try:
                proc.close()
            except Exception:  # noqa: BLE001
                pass
        if conn is not None:
            try:
                conn.close()
                await asyncio.wait_for(conn.wait_closed(), timeout=1.0)
            except Exception:  # noqa: BLE001
                pass

    async def close(self) -> None:
        """Close any persistent SSH session."""
        async with self._lock:
            await self._close_session_locked()

    async def _ensure_session_locked(self, asyncssh: Any, login_timeout: float = 8.0) -> Any:
        target = (self.config.host, self.config.port, self.config.username)
        if (
            self._conn is not None
            and self._proc is not None
            and self._connected_target == target
            and getattr(self._proc, "returncode", None) is None
        ):
            return self._proc

        await self._close_session_locked()
        connect_kwargs = self._build_connect_kwargs(asyncssh, login_timeout=login_timeout)
        conn = await asyncssh.connect(**connect_kwargs)
        try:
            proc = await conn.create_process(
                term_type="vt100",
                encoding="utf-8",
                errors="ignore",
            )
            # Consume initial banner / prompt (e.g. "TSS-7 Control Console\nTSS-7>")
            await _read_until_prompt(proc.stdout, timeout=3.0)
        except Exception:
            conn.close()
            raise

        self._conn = conn
        self._proc = proc
        self._connected_target = target
        return proc

    async def _exec_console(
        self, commands: list[str], login_timeout: float = 8.0, cmd_timeout: float = 4.0
    ) -> list[tuple[str, str]] | None:
        """Run commands in Crestron's persistent interactive Text Console PTY shell."""
        if not self.config.host:
            return None

        try:
            asyncssh = await self._get_asyncssh()
        except ImportError as err:
            self.last_error = f"asyncssh is not installed: {err}"
            _LOGGER.warning("asyncssh is not installed; skipping SSH command")
            return None

        results: list[tuple[str, str]] = []
        is_reboot = any(cmd.strip().lower() == "reboot" for cmd in commands)

        async with self._lock:
            for attempt in range(2):
                try:
                    results.clear()
                    proc = await self._ensure_session_locked(asyncssh, login_timeout=login_timeout)
                    for cmd in commands:
                        proc.stdin.write(f"{cmd}\r\n")
                        await proc.stdin.drain()
                        out = await _read_until_prompt(proc.stdout, timeout=cmd_timeout)
                        if not out and getattr(proc, "returncode", None) is not None:
                            raise ConnectionResetError("Crestron SSH console closed")
                        results.append((cmd, out))
                    if is_reboot:
                        await self._close_session_locked()
                    return results
                except ConnectionRefusedError as err:
                    await self._close_session_locked()
                    if attempt == 0:
                        _LOGGER.debug(
                            "SSH connection refused on %s:%s, retrying in 1s",
                            self.config.host,
                            self.config.port,
                        )
                        await asyncio.sleep(1.0)
                        continue
                    self.last_error = f"{type(err).__name__}: {err}"
                    _LOGGER.warning(
                        "Crestron SSH command failed on %s:%s: %s",
                        self.config.host,
                        self.config.port,
                        self.last_error,
                    )
                    return None
                except Exception as err:  # noqa: BLE001
                    await self._close_session_locked()
                    if attempt == 0:
                        _LOGGER.debug(
                            "Crestron SSH session reset on %s:%s (%s), reconnecting",
                            self.config.host,
                            self.config.port,
                            err,
                        )
                        continue
                    self.last_error = f"{type(err).__name__}: {err}"
                    _LOGGER.warning(
                        "Crestron SSH command failed on %s:%s: %s",
                        self.config.host,
                        self.config.port,
                        self.last_error,
                    )
                    return None
        return None

    async def run_commands(self, commands: list[str]) -> bool:
        """Run one or more Crestron console commands over SSH."""
        results = await self._exec_console(commands)
        if results is None:
            return False
        for cmd, out in results:
            if "error" in out.lower() or "invalid" in out.lower():
                _LOGGER.warning(
                    "Crestron SSH command %r on %s output: %r",
                    cmd,
                    self.config.host,
                    out.strip(),
                )
        return True

    async def set_brightness(self, percent: int) -> bool:
        """Set panel LCD brightness (1-100) with auto-brightness disabled."""
        clamped = max(1, min(100, int(percent)))
        return await self.run_commands(
            [
                "AUTOBRIGHTNESS LCDOFF",
                f"BRIGHTNESS {clamped}",
            ]
        )

    async def set_auto_brightness(
        self, min_level: int = 30, max_level: int = 100
    ) -> bool:
        """Restore Crestron-managed automatic LCD brightness (never FRAMEWORK)."""
        lo = max(1, min(100, int(min_level)))
        hi = max(lo, min(100, int(max_level)))
        return await self.run_commands(
            [
                "AUTOBRIGHTNESS CRESTRON",
                f"AUTOBRIGHTNESS LCDLO {lo}",
                f"AUTOBRIGHTNESS LCDHI {hi}",
                "AUTOBRIGHTNESS LCDON",
            ]
        )

    async def set_standby(self, standby: bool) -> bool:
        """Put panel display into standby or wake it."""
        cmd = "STANDBY on" if standby else "STANDBY off"
        return await self.run_commands([cmd])

    async def open_url(self, url: str) -> bool:
        """Open a URL in the Crestron kiosk browser."""
        return await self.run_commands([f"BROWSEROPEN {url}"])

    async def reboot(self) -> bool:
        """Reboot the Crestron touch panel over SSH."""
        _LOGGER.info("Rebooting Crestron panel at %s", self.config.host)
        return await self.run_commands(["reboot"])

    async def set_lightbar_rgb(self, red: int, green: int, blue: int) -> bool:
        """Set TSW-760-LB / 770-LB USB light bar RGB intensities (0-100) via reserved joins."""
        r = max(0, min(100, int(red)))
        g = max(0, min(100, int(green)))
        b = max(0, min(100, int(blue)))
        cmds: list[str] = []
        for digital_join, analog_join, val in (
            (30025, 33354, r),
            (30026, 33355, g),
            (30027, 33356, b),
        ):
            if val > 0:
                cmds.append(f"setanalogjoin {analog_join} {val}")
                cmds.append(f"setdigitaljoin {digital_join} 1")
            else:
                cmds.append(f"setdigitaljoin {digital_join} 0")
                cmds.append(f"setanalogjoin {analog_join} 0")
        return await self.run_commands(cmds)

    async def enable_lightbar_usb(self) -> bool:
        """Ensure PoE+ and USB power are enabled; reboot once if PoE+ was off."""
        res = await self._exec_console(["poeplus"])
        if res is None:
            return False
        poe_out = res[0][1].lower() if res else ""
        poe_is_off = bool(
            re.search(r"\b(off|disabled)\b", poe_out)
            and not re.search(r"\b(on|enabled)\b", poe_out)
        )
        cmds = ["poeplus on", "usbpower on"]
        if poe_is_off:
            _LOGGER.info(
                "PoE+ was disabled on %s; enabled PoE+ and rebooting panel to apply USB lightbar power",
                self.config.host,
            )
            cmds.append("reboot")
        return await self.run_commands(cmds)

    async def get_wifi_status(self) -> bool | None:
        """Return True if panel Wi-Fi is connected, False if enabled/disconnected, None if wired."""
        res = await self._exec_console(["WIFISTATUS"], login_timeout=6.0, cmd_timeout=3.0)
        if not res:
            return None
        out = res[0][1].lower()
        if "connected" in out and "disconnected" not in out:
            return True
        if "disconnected" in out or "enabled" in out:
            return False
        return None

    async def get_model(self) -> str | None:
        """Query the Crestron panel model (e.g. TSW-760, TSS-760, TSW-1070) via SSH."""
        res = await self._exec_console(["VER", "MODEL"], login_timeout=6.0, cmd_timeout=3.0)
        if not res:
            return None
        for _cmd, out in res:
            match = re.search(r"\b(TS[SW]-\d{1,4}(?:-[A-Z0-9]+)?)\b", out, re.IGNORECASE)
            if match:
                return match.group(1).upper()
        return None

    async def init_panel_session(self, init_lightbar: bool) -> tuple[bool | None, str | None]:
        """Run startup Wi-Fi, model, and optional PoE+/USB lightbar checks in one SSH session."""
        cmds = ["WIFISTATUS", "VER"]
        if init_lightbar:
            cmds.append("poeplus")
        res = await self._exec_console(cmds, login_timeout=8.0, cmd_timeout=3.0)
        if not res:
            return None, None

        wifi_out = res[0][1].lower() if len(res) > 0 else ""
        wifi_status: bool | None = None
        if "connected" in wifi_out and "disconnected" not in wifi_out:
            wifi_status = True
        elif "disconnected" in wifi_out or "enabled" in wifi_out:
            wifi_status = False

        ver_out = res[1][1] if len(res) > 1 else ""
        match = re.search(r"\b(TS[SW]-\d{1,4}(?:-[A-Z0-9]+)?)\b", ver_out, re.IGNORECASE)
        model = match.group(1).upper() if match else None

        if init_lightbar and len(res) > 2:
            poe_out = res[2][1].lower()
            poe_is_off = bool(
                re.search(r"\b(off|disabled)\b", poe_out)
                and not re.search(r"\b(on|enabled)\b", poe_out)
            )
            followup = ["poeplus on", "usbpower on"]
            if poe_is_off:
                _LOGGER.info(
                    "PoE+ was disabled on %s; enabled PoE+ and rebooting panel to apply USB lightbar power",
                    self.config.host,
                )
                followup.append("reboot")
            await self.run_commands(followup)

        return wifi_status, model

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

        connect_kwargs = self._build_connect_kwargs(asyncssh, login_timeout=8.0)

        async with self._lock:
            await self._close_session_locked()
            try:
                _LOGGER.info(
                    "Provisioning Crestron UserProject on %s:%s (%d bytes)",
                    self.config.host,
                    self.config.port,
                    len(zip_bytes),
                )
                async with asyncssh.connect(**connect_kwargs) as conn:
                    async with conn.start_sftp_client() as sftp:
                        async with sftp.open("/display/alarmo_panel.ch5z", "wb") as remote_file:
                            await remote_file.write(zip_bytes)

                    async with conn.create_process(
                        term_type="vt100",
                        encoding="utf-8",
                        errors="ignore",
                    ) as proc:
                        await _read_until_prompt(proc.stdout, timeout=3.0)
                        for cmd in (
                            "APPMODE DISABLE",
                            "BROWSERCACHE OFF",
                            "PROJECTLOAD",
                        ):
                            proc.stdin.write(f"{cmd}\r\n")
                            await proc.stdin.drain()
                            out = await _read_until_prompt(proc.stdout, timeout=8.0)
                            _LOGGER.info(
                                "Crestron %s -> %s: %r",
                                self.config.host,
                                cmd,
                                out.strip(),
                            )
                        try:
                            proc.stdin.write("bye\r\n")
                            await proc.stdin.drain()
                        except Exception:  # noqa: BLE001
                            pass
                return True
            except Exception as err:  # noqa: BLE001
                self.last_error = f"{type(err).__name__}: {err}"
                _LOGGER.warning(
                    "Failed to provision Crestron UserProject on %s: %s",
                    self.config.host,
                    self.last_error,
                )
                return False
