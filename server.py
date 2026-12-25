import argparse
import asyncio
import fcntl
import os
import struct
from contextlib import asynccontextmanager
from enum import Enum
from glob import glob
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

DEVICE_GLOB = os.environ.get("DEVICE_GLOB", "/dev/v4l/by-id/*BCC950*-video-index0")
INDEX_HTML = Path(__file__).with_name("index.html")
ICON_SVG = Path(__file__).with_name("icon.svg")

# Constants from linux/videodev2.h and linux/v4l2-controls.h
VIDIOC_G_CTRL = 0xC008561B
VIDIOC_S_CTRL = 0xC008561C
ZOOM_ABSOLUTE = 0x009A090D
PAN_SPEED = 0x009A0920
TILT_SPEED = 0x009A0921

ZOOM_MIN, ZOOM_MAX, ZOOM_STEP = 100, 500, 5

# The motor runs until told to stop, so halt it if the client stops refreshing.
MOVE_TIMEOUT = 0.5


class Direction(str, Enum):
    left = "left"
    right = "right"
    up = "up"
    down = "down"


class Zoom(str, Enum):
    zoom_in = "in"
    zoom_out = "out"


PAN_TILT = {
    Direction.left: (-1, 0),
    Direction.right: (1, 0),
    Direction.up: (0, 1),
    Direction.down: (0, -1),
}


class Camera:
    def __init__(self):
        self._stop_timer: asyncio.TimerHandle | None = None

    def _ioctl(self, request: int, control: int, value: int = 0) -> int:
        paths = glob(DEVICE_GLOB)
        if not paths:
            raise OSError("BCC950 not found, is it plugged in?")
        fd = os.open(paths[0], os.O_RDWR)
        try:
            result = fcntl.ioctl(fd, request, struct.pack("Ii", control, value))
        finally:
            os.close(fd)
        return struct.unpack("Ii", result)[1]

    def _cancel_timer(self):
        if self._stop_timer:
            self._stop_timer.cancel()
            self._stop_timer = None

    def move(self, direction: Direction):
        self._cancel_timer()
        self._stop_timer = asyncio.get_running_loop().call_later(MOVE_TIMEOUT, self.stop)
        pan, tilt = PAN_TILT[direction]
        self._ioctl(VIDIOC_S_CTRL, PAN_SPEED, pan)
        self._ioctl(VIDIOC_S_CTRL, TILT_SPEED, tilt)

    def stop(self):
        self._cancel_timer()
        try:
            self._ioctl(VIDIOC_S_CTRL, PAN_SPEED, 0)
        finally:
            self._ioctl(VIDIOC_S_CTRL, TILT_SPEED, 0)

    @property
    def zoom(self) -> int:
        return self._ioctl(VIDIOC_G_CTRL, ZOOM_ABSOLUTE)

    @zoom.setter
    def zoom(self, value: int):
        self._ioctl(VIDIOC_S_CTRL, ZOOM_ABSOLUTE, max(ZOOM_MIN, min(ZOOM_MAX, value)))


camera = Camera()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    if glob(DEVICE_GLOB):
        camera.stop()


app = FastAPI(title="BCC950 control", lifespan=lifespan)


@app.exception_handler(OSError)
async def camera_error(_: Request, exc: OSError):
    return JSONResponse({"detail": str(exc)}, status_code=503)


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(INDEX_HTML)


@app.get("/icon.svg", include_in_schema=False)
async def icon():
    return FileResponse(ICON_SVG)


@app.get("/api/status")
async def status():
    return {"zoom": camera.zoom}


@app.post("/api/move/{direction}")
async def move(direction: Direction):
    """Move for up to MOVE_TIMEOUT seconds; repeat the call to keep moving."""
    camera.move(direction)
    return {"moving": direction}


@app.post("/api/stop")
async def stop():
    camera.stop()
    return {"moving": None}


@app.post("/api/zoom/{zoom}")
async def zoom(zoom: Zoom):
    camera.zoom += ZOOM_STEP if zoom is Zoom.zoom_in else -ZOOM_STEP
    return {"zoom": camera.zoom}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Web remote for the Logitech BCC950")
    parser.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to allow other devices")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)
