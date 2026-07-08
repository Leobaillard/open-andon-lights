import asyncio
import json
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class ModuleConfig:
    name: str
    description: str
    config_schema: list[dict[str, Any]] = field(default_factory=list)


class AndonControlModule(ABC):
    """Base class for control modules that drive the Andon lights."""

    @property
    @abstractmethod
    def config(self) -> ModuleConfig:
        pass

    @abstractmethod
    async def activate(self, serial: "SerialDevice") -> None:
        pass

    @abstractmethod
    async def tick(self, serial: "SerialDevice") -> None:
        pass

    async def deactivate(self) -> None:
        pass

    def get_preview_state(self) -> dict[str, Any]:
        return {"leds": [], "effects": {}}


class ModuleRegistry:
    def __init__(self):
        self._modules: dict[str, AndonControlModule] = {}
        self._active: str | None = None
        self._state: dict[str, Any] = {}

    def register(self, module: AndonControlModule) -> None:
        self._modules[module.config.name] = module

    @property
    def active_name(self) -> str | None:
        return self._active

    @property
    def active_module(self) -> AndonControlModule | None:
        if self._active:
            return self._modules.get(self._active)
        return None

    @property
    def state(self) -> dict[str, Any]:
        return self._state

    def set_state(self, key: str, value: Any) -> None:
        self._state[key] = value

    async def activate(self, name: str, serial: "SerialDevice") -> bool:
        if name not in self._modules:
            return False
        if self._active and self._active in self._modules:
            await self._modules[self._active].deactivate()
        self._active = name
        await self._modules[name].activate(serial)
        return True

    def list_modules(self) -> list[dict[str, Any]]:
        result = []
        for name, mod in self._modules.items():
            result.append({
                "name": mod.config.name,
                "description": mod.config.description,
                "config_schema": mod.config.config_schema,
                "active": name == self._active,
            })
        return result


class SerialDevice:
    """Async serial device wrapper for JSON-over-serial protocol."""

    def __init__(self, port: str = "/dev/ttyUSB0", baudrate: int = 115200):
        self.port = port
        self.baudrate = baudrate
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._connected = False
        self._read_task: asyncio.Task | None = None
        self._response_handlers: dict[str, asyncio.Future] = {}
        self._last_id = 0

    @property
    def connected(self) -> bool:
        return self._connected

    @staticmethod
    def detect_ports() -> list[str]:
        ports = []
        patterns = [
            r"/dev/ttyUSB\d+",
            r"/dev/ttyCH34\d+",
            r"/dev/ttyACM\d+",
            r"/dev/cu.usbmodem\d+",
        ]
        for pattern in patterns:
            for p in Path("/dev").iterdir():
                if re.match(pattern, p.name) and p.is_char_device():
                    ports.append(str(p))
        return sorted(set(ports))

    async def connect(self) -> bool:
        try:
            import serial_asyncio
            self._reader, self._writer = await serial_asyncio.open_serial_connection(
                url=self.port, baudrate=self.baudrate
            )
            self._connected = True
            self._read_task = asyncio.create_task(self._read_loop())
            logger.info(f"Connected to {self.port}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to {self.port}: {e}")
            self._connected = False
            return False

    async def disconnect(self) -> None:
        self._connected = False
        if self._read_task:
            self._read_task.cancel()
            try:
                await self._read_task
            except asyncio.CancelledError:
                pass
        if self._writer:
            self._writer.close()
            try:
                await self._writer.wait_closed()
            except Exception:
                pass
        self._reader = None
        self._writer = None

    async def _read_loop(self) -> None:
        buffer = ""
        while self._connected and self._reader:
            try:
                line = await self._reader.readline()
                if not line:
                    break
                text = line.decode("utf-8", errors="replace").strip()
                if not text:
                    continue
                buffer += text
                while "\n" in buffer:
                    msg, buffer = buffer.split("\n", 1)
                    msg = msg.strip()
                    if msg:
                        await self._handle_message(msg)
            except Exception as e:
                if self._connected:
                    logger.error(f"Read error: {e}")
                break

    async def _handle_message(self, msg: str) -> None:
        try:
            data = json.loads(msg)
            req_id = data.get("id")
            if req_id is not None and req_id in self._response_handlers:
                fut = self._response_handlers.pop(req_id)
                if not fut.done():
                    fut.set_result(data)
        except json.JSONDecodeError:
            pass

    def _next_id(self) -> int:
        self._last_id += 1
        return self._last_id

    async def send(self, cmd: str, **kwargs) -> dict[str, Any] | None:
        if not self._connected or not self._writer:
            return None
        msg = {"cmd": cmd, "id": self._next_id()}
        msg.update(kwargs)
        json_str = json.dumps(msg) + "\n"
        self._writer.write(json_str.encode("utf-8"))
        await self._writer.drain()
        return None

    async def send_and_wait(self, cmd: str, timeout: float = 2.0, **kwargs) -> dict[str, Any] | None:
        if not self._connected or not self._writer:
            return None
        req_id = self._next_id()
        msg = {"cmd": cmd, "id": req_id}
        msg.update(kwargs)
        json_str = json.dumps(msg) + "\n"
        self._writer.write(json_str.encode("utf-8"))
        await self._writer.drain()
        fut = asyncio.get_event_loop().create_future()
        self._response_handlers[req_id] = fut
        try:
            return await asyncio.wait_for(fut, timeout=timeout)
        except asyncio.TimeoutError:
            self._response_handlers.pop(req_id, None)
            return None
        except Exception:
            self._response_handlers.pop(req_id, None)
            raise
