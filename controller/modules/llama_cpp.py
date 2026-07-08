import asyncio
import logging
from dataclasses import dataclass
from typing import Any

import httpx

from .base import AndonControlModule, ModuleConfig, ModuleRegistry, SerialDevice
from .config import DEFAULT_CONFIG_PATH, save_config

logger = logging.getLogger(__name__)


def _persist_llama_config(key: str, value: Any) -> None:
    """Persist a single llama_cpp config key to config.yaml."""
    import yaml
    with open(DEFAULT_CONFIG_PATH) as f:
        data = yaml.safe_load(f) or {}
    if "llama_cpp" not in data:
        data["llama_cpp"] = {}
    data["llama_cpp"][key] = value
    save_config(DEFAULT_CONFIG_PATH, data)


@dataclass
class LlamaMetrics:
    prompt_tokens_per_sec: float = 0.0
    predicted_tokens_per_sec: float = 0.0
    requests_processing: int = 0
    requests_deferred: int = 0
    busy_slots: int = 0
    total_slots: int = 0
    slot_details: list[dict] = None

    def __post_init__(self):
        if self.slot_details is None:
            self.slot_details = []


class LlamaCppModule(AndonControlModule):
    """
    Maps llama.cpp server metrics to Andon light states.

    Ring 0 (Green) - Prompt processing:
      Idle: slow breathe green
      Active: pulse intensity proportional to prompt tokens/sec (5-100 range)

    Ring 1 (Yellow) - Token generation:
      Idle: off
      Active: clockwise chase, speed proportional to predicted tokens/sec
      Color shifts yellow -> orange -> red as speed drops

    Ring 2 (Slot status) - One LED per slot (max 12):
      Off: no such slot
      White: available (not processing)
      Red solid: processing
      Red blink: deferred/queued
      All red strobe: error state (context full, etc.)
    """

    def __init__(self, registry: ModuleRegistry, config: dict[str, Any] | None = None):
        llama_config = (config or {}).get("llama_cpp", {})
        self._server_url = llama_config.get("server_url", "http://localhost:8080")
        self._poll_interval = llama_config.get("poll_interval", 1.0)
        self._metrics: LlamaMetrics = LlamaMetrics()
        self._registry = registry
        self._task: asyncio.Task | None = None
        self._prev_prompt_tps = 0.0
        self._prev_predicted_tps = 0.0
        self._prompt_total_prev = 0.0
        self._predicted_total_prev = 0.0

    @property
    def config(self) -> ModuleConfig:
        return ModuleConfig(
            name="llama_cpp",
            description="Display llama.cpp server metrics and slot utilization on Andon lights",
            config_schema=[
                {
                    "key": "server_url",
                    "label": "llama.cpp Server URL",
                    "type": "text",
                    "default": "http://localhost:8080",
                },
                {
                    "key": "poll_interval",
                    "label": "Poll Interval (seconds)",
                    "type": "range",
                    "min": 0.5,
                    "max": 10,
                    "default": 1.0,
                    "step": 0.5,
                },
                {
                    "key": "brightness",
                    "label": "Brightness",
                    "type": "range",
                    "min": 0,
                    "max": 255,
                    "default": 128,
                },
            ],
        )

    async def activate(self, serial: SerialDevice) -> None:
        await serial.send("all.clear")
        await serial.send("brightness.set", brightness=128)
        self._task = asyncio.create_task(self._poll_loop(serial))

    async def deactivate(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def tick(self, serial: SerialDevice) -> None:
        pass

    async def set_config(self, key: str, value: any) -> None:
        if key == "server_url":
            self._server_url = value
        elif key == "poll_interval":
            self._poll_interval = float(value)
        elif key == "brightness":
            pass
        _persist_llama_config(key, value)

    async def _poll_loop(self, serial: SerialDevice) -> None:
        async with httpx.AsyncClient(timeout=5.0) as client:
            while self._task and not self._task.cancelled():
                try:
                    metrics = await self._fetch_metrics(client)
                    self._metrics = metrics
                    self._registry.set_state("llama_metrics", {
                        "prompt_tps": metrics.prompt_tokens_per_sec,
                        "predicted_tps": metrics.predicted_tokens_per_sec,
                        "requests_processing": metrics.requests_processing,
                        "requests_deferred": metrics.requests_deferred,
                        "busy_slots": metrics.busy_slots,
                        "total_slots": metrics.total_slots,
                    })
                    await self._apply_to_lights(serial, metrics)
                except Exception as e:
                    logger.warning(f"Poll error: {e}")
                try:
                    await asyncio.sleep(self._poll_interval)
                except asyncio.CancelledError:
                    break

    async def _fetch_metrics(self, client: httpx.AsyncClient) -> LlamaMetrics:
        metrics = LlamaMetrics()

        try:
            resp = await client.get(f"{self._server_url}/slots")
            if resp.status_code == 200:
                slots = resp.json()
                metrics.slot_details = slots
                metrics.total_slots = len(slots)
                metrics.busy_slots = sum(1 for s in slots if s.get("is_processing"))
        except Exception as e:
            logger.debug(f"Failed to fetch slots: {e}")

        try:
            resp = await client.get(f"{self._server_url}/metrics")
            if resp.status_code == 200:
                metrics.prompt_tokens_per_sec = self._parse_gauge(
                    resp.text, "llamacpp:prompt_tokens_seconds"
                )
                metrics.predicted_tokens_per_sec = self._parse_gauge(
                    resp.text, "llamacpp:predicted_tokens_seconds"
                )
                metrics.requests_processing = int(self._parse_gauge(
                    resp.text, "llamacpp:requests_processing"
                ) or 0)
                metrics.requests_deferred = int(self._parse_gauge(
                    resp.text, "llamacpp:requests_deferred"
                ) or 0)
        except Exception as e:
            logger.debug(f"Failed to fetch metrics: {e}")

        return metrics

    @staticmethod
    def _parse_gauge(text: str, name: str) -> float | None:
        for line in text.split("\n"):
            if line.startswith(name + " "):
                try:
                    return float(line.split()[-1])
                except (ValueError, IndexError):
                    pass
        for line in text.split("\n"):
            if line.startswith(name + "{"):
                try:
                    return float(line.split()[-1])
                except (ValueError, IndexError):
                    pass
        return None

    async def _apply_to_lights(self, serial: SerialDevice, m: LlamaMetrics) -> None:
        await self._apply_ring_prompt(serial, m)
        await self._apply_ring_generation(serial, m)
        await self._apply_ring_slots(serial, m)

    async def _apply_ring_prompt(self, serial: SerialDevice, m: LlamaMetrics) -> None:
        tps = m.prompt_tokens_per_sec
        is_active = tps > 0 and (m.requests_processing > 0 or m.busy_slots > 0)
        if not is_active:
            await serial.send("ring.effect", ring=0, effect="breathe", speed=3000, hue_offset=0)
            await serial.send("ring.set", ring=0, r=0, g=100, b=0)
        else:
            intensity = min(255, max(30, int(tps / 200 * 255)))
            g = intensity
            r = 255 - g if tps < 10 else 0
            speed = max(1000, min(3000, int(3000 - tps * 10)))
            await serial.send("ring.set", ring=0, r=r, g=g, b=0)
            await serial.send("ring.effect", ring=0, effect="breathe", speed=speed, hue_offset=0)

    async def _apply_ring_generation(self, serial: SerialDevice, m: LlamaMetrics) -> None:
        tps = m.predicted_tokens_per_sec
        is_active = tps > 0 and (m.requests_processing > 0 or m.busy_slots > 0)
        if not is_active:
            await serial.send("ring.clear", ring=1)
            return

        if tps >= 30:
            r, g, b = 255, 255, 0
        elif tps >= 15:
            r, g, b = 255, 165, 0
        else:
            r, g, b = 255, 80, 0

        speed = max(30, min(200, int(200 - tps * 5)))
        await serial.send("ring.set", ring=1, r=r, g=g, b=b)
        await serial.send("ring.effect", ring=1, effect="chase", speed=speed, hue_offset=0)

    async def _apply_ring_slots(self, serial: SerialDevice, m: LlamaMetrics) -> None:
        has_error = m.requests_deferred > m.total_slots * 0.5 if m.total_slots > 0 else False

        if has_error and m.total_slots > 0:
            await serial.send("ring.set", ring=2, r=255, g=0, b=0)
            await serial.send("ring.effect", ring=2, effect="strobe", speed=200, hue_offset=0)
            return

        total_slots = m.total_slots
        for i in range(12):
            if total_slots <= 0:
                await serial.send("led.set", ring=2, index=i, r=0, g=0, b=0)
                continue

            slot_idx = i * total_slots // 12
            if slot_idx < len(m.slot_details):
                slot = m.slot_details[slot_idx]
                if slot.get("is_processing"):
                    await serial.send("led.set", ring=2, index=i, r=255, g=0, b=0)
                else:
                    await serial.send("led.set", ring=2, index=i, r=200, g=200, b=200)
            else:
                await serial.send("led.set", ring=2, index=i, r=0, g=0, b=0)

        await serial.send("ring.effect", ring=2, effect="none")

    def get_config(self) -> dict:
        return {
            "server_url": self._server_url,
            "poll_interval": self._poll_interval,
        }

    def get_preview_state(self) -> dict:
        slot_leds = []
        has_error = self._metrics.requests_deferred > self._metrics.total_slots * 0.5 if self._metrics.total_slots > 0 else False
        total_slots = self._metrics.total_slots
        for i in range(12):
            if has_error and total_slots > 0:
                slot_leds.append({"r": 255, "g": 0, "b": 0})
            elif total_slots <= 0:
                slot_leds.append({"r": 0, "g": 0, "b": 0})
            else:
                slot_idx = i * total_slots // 12
                if slot_idx < len(self._metrics.slot_details):
                    slot = self._metrics.slot_details[slot_idx]
                    if slot.get("is_processing"):
                        slot_leds.append({"r": 255, "g": 0, "b": 0})
                    else:
                        slot_leds.append({"r": 200, "g": 200, "b": 200})
                else:
                    slot_leds.append({"r": 0, "g": 0, "b": 0})

        prompt_tps = self._metrics.prompt_tokens_per_sec
        pred_tps = self._metrics.predicted_tokens_per_sec
        is_active = self._metrics.requests_processing > 0 or self._metrics.busy_slots > 0
        prompt_active = prompt_tps > 0 and is_active
        gen_active = pred_tps > 0 and is_active

        return {
            "metrics": {
                "prompt_tps": prompt_tps,
                "predicted_tps": pred_tps,
                "requests_processing": self._metrics.requests_processing,
                "requests_deferred": self._metrics.requests_deferred,
                "busy_slots": self._metrics.busy_slots,
                "total_slots": total_slots,
            },
            "ring_effects": {
                0: "pulse" if prompt_active else "breathe",
                1: "chase" if gen_active else "none",
                2: "none",
            },
            "slot_leds": slot_leds,
        }
