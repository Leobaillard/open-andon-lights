import asyncio
import logging
from dataclasses import field

from .base import AndonControlModule, ModuleConfig, SerialDevice

logger = logging.getLogger(__name__)


class ManualModule(AndonControlModule):
    @property
    def config(self) -> ModuleConfig:
        return ModuleConfig(
            name="manual",
            description="Manual test mode — exercise individual LEDs, rings, and effects",
            config_schema=[
                {
                    "key": "brightness",
                    "label": "Brightness",
                    "type": "range",
                    "min": 0,
                    "max": 255,
                    "default": 128,
                }
            ],
        )

    def __init__(self):
        self._ring_colors = [[0, 0, 0] for _ in range(3)]
        self._ring_effects = ["none"] * 3
        self._led_matrix = [[{"r": 0, "g": 0, "b": 0} for _ in range(12)] for _ in range(3)]
        self._brightness = 128

    async def activate(self, serial: SerialDevice) -> None:
        await serial.send("all.clear")

    async def tick(self, serial: SerialDevice) -> None:
        pass

    async def set_led(self, serial: SerialDevice, ring: int, index: int, r: int, g: int, b: int) -> bool:
        ok = await serial.send("led.set", ring=ring, index=index, r=r, g=g, b=b)
        self._led_matrix[ring][index] = {"r": r, "g": g, "b": b}
        self._ring_effects[ring] = "none"
        return ok is not None

    async def set_ring(self, serial: SerialDevice, ring: int, r: int, g: int, b: int) -> bool:
        ok = await serial.send("ring.set", ring=ring, r=r, g=g, b=b)
        self._ring_colors[ring] = [r, g, b]
        self._ring_effects[ring] = "none"
        return ok is not None

    async def clear_ring(self, serial: SerialDevice, ring: int) -> bool:
        ok = await serial.send("ring.clear", ring=ring)
        self._ring_colors[ring] = [0, 0, 0]
        self._led_matrix[ring] = [{"r": 0, "g": 0, "b": 0} for _ in range(12)]
        self._ring_effects[ring] = "none"
        return ok is not None

    async def set_effect(self, serial: SerialDevice, ring: int, effect: str, speed: int = 100, hue_offset: int = 0) -> bool:
        ok = await serial.send("ring.effect", ring=ring, effect=effect, speed=speed, hue_offset=hue_offset)
        self._ring_effects[ring] = effect
        return ok is not None

    async def set_brightness(self, serial: SerialDevice, brightness: int) -> bool:
        self._brightness = brightness
        return await serial.send("brightness.set", brightness=brightness) is not None

    async def set_all(self, serial: SerialDevice, r: int, g: int, b: int) -> bool:
        return await serial.send("all.set", r=r, g=g, b=b) is not None

    async def clear_all(self, serial: SerialDevice) -> bool:
        return await serial.send("all.clear") is not None

    def get_preview_state(self) -> dict:
        return {
            "leds": self._led_matrix,
            "ring_colors": self._ring_colors,
            "ring_effects": self._ring_effects,
            "brightness": self._brightness,
        }
