import argparse
import asyncio
import logging
import signal
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader

from modules.base import ModuleRegistry, SerialDevice
from modules.config import load_config
from modules.manual import ManualModule
from modules.llama_cpp import LlamaCppModule

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent
WEB_DIR = BASE_DIR / "web"

config = load_config()

module_registry = ModuleRegistry()
serial_config = config["serial"]
serial_device = SerialDevice(
    port=serial_config["port"],
    baudrate=serial_config["baudrate"],
)

manual_module = ManualModule()
llama_module = LlamaCppModule(module_registry, config)

module_registry.register(manual_module)
module_registry.register(llama_module)

_reconnect_task: asyncio.Task | None = None


async def _connect_with_retry():
    """Try to connect, retrying every 5s until success."""
    port = serial_device.port
    attempt = 0
    while True:
        attempt += 1
        logger.info(f"Connecting to {port} (attempt {attempt})...")
        ok = await serial_device.connect()
        if ok:
            logger.info(f"Connected to {port}")
            return
        ports = SerialDevice.detect_ports()
        if ports:
            logger.warning(f"Port {port} not available. Detected: {ports}")
        else:
            logger.warning("No serial ports detected.")
        await asyncio.sleep(5)


async def _reconnect_loop():
    """Watch for disconnect and retry connection."""
    global _reconnect_task
    _reconnect_task = None
    while True:
        if not serial_device.connected:
            await _connect_with_retry()
            # Activate default module if configured
            default_mod = config.get("default_module")
            if default_mod and module_registry.active_name != default_mod:
                await module_registry.activate(default_mod, serial_device)
                logger.info(f"Activated module: {default_mod}")
        await asyncio.sleep(3)
        if not serial_device.connected:
            logger.warning("Device disconnected. Reconnecting...")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Andon Lights Controller starting")
    logger.info(f"Config: serial={serial_config['port']} @ {serial_config['baudrate']} baud")

    # Start background reconnect loop
    asyncio.create_task(_reconnect_loop())

    yield

    # Shutdown
    global _reconnect_task
    if _reconnect_task:
        _reconnect_task.cancel()
        try:
            await _reconnect_task
        except asyncio.CancelledError:
            pass
    await serial_device.disconnect()
    logger.info("Controller shut down")


app = FastAPI(title="Andon Lights Controller", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")
jinja_env = Environment(loader=FileSystemLoader(str(WEB_DIR / "templates")), cache_size=0)
templates = Jinja2Templates(env=jinja_env)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {
        "modules": module_registry.list_modules(),
        "connected": serial_device.connected,
        "active_module": module_registry.active_name,
        "config_port": serial_config["port"],
    })


@app.get("/manual", response_class=HTMLResponse)
async def manual_page(request: Request):
    preview = manual_module.get_preview_state() if module_registry.active_name == "manual" else {}
    return templates.TemplateResponse(request, "manual.html", {
        "connected": serial_device.connected,
        "active_module": module_registry.active_name,
        "preview": preview,
    })


@app.get("/llama-cpp", response_class=HTMLResponse)
async def llama_page(request: Request):
    preview = llama_module.get_preview_state() if module_registry.active_name == "llama_cpp" else {}
    mod_config = llama_module.get_config()
    return templates.TemplateResponse(request, "llama_cpp.html", {
        "connected": serial_device.connected,
        "active_module": module_registry.active_name,
        "preview": preview,
        "mod_config": mod_config,
    })


@app.get("/api/status")
async def api_status():
    return {
        "connected": serial_device.connected,
        "port": serial_device.port if serial_device.connected else None,
        "active_module": module_registry.active_name,
        "modules": module_registry.list_modules(),
        "state": module_registry.state,
    }


@app.get("/api/ports")
async def api_ports():
    return {"ports": SerialDevice.detect_ports()}


@app.post("/api/connect")
async def api_connect(request: Request):
    body = await request.json()
    port = body.get("port", serial_config["port"])
    serial_device.port = port
    ok = await serial_device.connect()
    return {"connected": ok, "port": port}


@app.post("/api/disconnect")
async def api_disconnect():
    await serial_device.disconnect()
    return {"connected": False}


@app.post("/api/module/activate")
async def api_activate_module(name: str = Form(None)):
    if not name:
        raise HTTPException(400, "module name required")
    if not serial_device.connected:
        raise HTTPException(412, "device not connected")
    ok = await module_registry.activate(name, serial_device)
    if not ok:
        raise HTTPException(404, f"module '{name}' not found")
    return {"active": name}


@app.post("/api/manual/led")
async def api_manual_led(request: Request):
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    body = await request.json()
    await manual_module.set_led(
        serial_device,
        ring=int(body["ring"]),
        index=int(body["index"]),
        r=int(body["r"]),
        g=int(body["g"]),
        b=int(body["b"]),
    )
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/manual/ring")
async def api_manual_ring(request: Request):
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    body = await request.json()
    await manual_module.set_ring(
        serial_device,
        ring=int(body["ring"]),
        r=int(body["r"]),
        g=int(body["g"]),
        b=int(body["b"]),
    )
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/manual/ring/clear")
async def api_manual_ring_clear(request: Request):
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    body = await request.json()
    await manual_module.clear_ring(serial_device, int(body["ring"]))
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/manual/effect")
async def api_manual_effect(request: Request):
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    body = await request.json()
    await manual_module.set_effect(
        serial_device,
        ring=int(body["ring"]),
        effect=body.get("effect", "none"),
        speed=int(body.get("speed", 100)),
        hue_offset=int(body.get("hue_offset", 0)),
    )
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/manual/brightness")
async def api_manual_brightness(request: Request):
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    body = await request.json()
    await manual_module.set_brightness(serial_device, int(body["brightness"]))
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/manual/all")
async def api_manual_all(r: int = Form(0), g: int = Form(0), b: int = Form(0)):
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    await manual_module.set_all(serial_device, r=r, g=g, b=b)
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/manual/clear")
async def api_manual_clear():
    if not serial_device.connected or module_registry.active_name != "manual":
        raise HTTPException(412, "not connected or manual module not active")
    await manual_module.clear_all(serial_device)
    return {"ok": True, "preview": manual_module.get_preview_state()}


@app.post("/api/llama-cpp/config")
async def api_llama_config(request: Request):
    if not serial_device.connected or module_registry.active_name != "llama_cpp":
        raise HTTPException(412, "not connected or llama_cpp module not active")
    body = await request.json()
    key = body.get("key")
    value = body.get("value")
    if key:
        await llama_module.set_config(key, value)
    return {"ok": True}


@app.get("/api/preview/manual")
async def api_preview_manual():
    return manual_module.get_preview_state()


@app.get("/api/preview/llama-cpp")
async def api_preview_llama():
    return llama_module.get_preview_state()


def main():
    parser = argparse.ArgumentParser(description="Andon Lights Controller")
    parser.add_argument("--config", type=Path, default=None, help="Path to config.yaml")
    parser.add_argument("--host", type=str, default=None, help="Bind host (overrides config)")
    parser.add_argument("--port", type=int, default=None, help="Bind port (overrides config)")
    args = parser.parse_args()

    # Reload config if --config given
    global config, serial_config, serial_device
    if args.config:
        config = load_config(args.config)
        serial_config = config["serial"]
        serial_device = SerialDevice(
            port=serial_config["port"],
            baudrate=serial_config["baudrate"],
        )

    host = args.host or config["server"]["host"]
    port = args.port or config["server"]["port"]
    logger.info(f"Starting Andon Lights Controller on {host}:{port}")
    uvicorn.run("main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
