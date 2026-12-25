# BCC950 remote

Turn, tilt and zoom a Logitech BCC950 ConferenceCam from your browser.

![The remote in a browser window, with the pop-out window beside it](docs/hero.png)

## What you need

- A Linux PC with the BCC950 plugged in over USB
- Docker Engine (Docker Desktop runs in a virtual machine and can't reach the camera)
- Chrome or Edge, if you want the pop-out window

## Quick start

Run the published image, no download of this repo needed:

```bash
docker run -d --name bcc950-remote --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  -v /dev:/host/dev:ro \
  --device-cgroup-rule 'c 81:* rw' \
  -e 'DEVICE_GLOB=/host/dev/v4l/by-id/*BCC950*-video-index0' \
  --cap-drop ALL --security-opt no-new-privileges --read-only \
  ghcr.io/mrlaki5/logitech-bcc950-remote:latest
```

Open <http://127.0.0.1:8000>. The `-v` and `--device-cgroup-rule` options let the container find the camera while keeping it limited to video devices.

To stop and remove it:

```bash
docker rm -f bcc950-remote
```

To update, remove it, run `docker pull ghcr.io/mrlaki5/logitech-bcc950-remote:latest`, and start it again.

## Run it from source

This needs Docker Compose. From a copy of this repo:

```bash
docker compose up -d
```

Open <http://127.0.0.1:8000>.

The remote starts again after a reboot, as long as Docker itself starts at boot. To stop and remove it:

```bash
docker compose down
```

After changing the code, run `docker compose up -d --build`.

## Use it

| To | Do this |
| --- | --- |
| Move the camera | Hold an arrow button or an arrow key. It stops when you let go. |
| Aim precisely | Tap briefly. The motor is fast. |
| Zoom | Hold `+` or `−`, on the page or the keyboard. |
| See the picture | Click **Show preview** and allow camera access. |
| Keep the remote on top of other windows | Click **Pop out**. Keep the original tab open. |

Left and right are mirrored, to match the mirrored preview and the way calls show you to yourself.

![The page with preview off, preview on, camera in use, and dark mode](docs/states.png)

### Preview during calls

Only one program can show the camera's picture at a time. If another program has it, you'll see "Camera is in use by another program", but moving and zooming still work. Before joining a call in another app, click **Hide preview** to free the camera.

## Settings

These apply when you run with Docker Compose. The defaults work without any setup. To change them, copy the example file and edit `.env`:

```bash
cp .env.example .env
```

Then run `docker compose up -d` again.

| Setting | Default | Purpose |
| --- | --- | --- |
| `PORT` | `8000` | Port the page opens on |
| `BIND` | `127.0.0.1` | Set to `0.0.0.0` to allow other devices on your network |

There is no login, so with `BIND=0.0.0.0` anyone on your network can move the camera. Preview and pop-out don't work from other devices, because browsers only allow them on localhost or HTTPS.

## Control it from scripts

```bash
curl -X POST http://127.0.0.1:8000/api/move/left
```

| Request | Effect |
| --- | --- |
| `POST /api/move/{left,right,up,down}` | Moves for up to half a second. Repeat it to keep moving. |
| `POST /api/stop` | Stops moving |
| `POST /api/zoom/{in,out}` | Zooms one small step |
| `GET /api/status` | Returns the zoom level, from 100 (1×) to 500 (5×) |

Here `left` and `right` are the camera's own directions, so they are the opposite of the buttons on the page. Interactive API docs are at <http://127.0.0.1:8000/docs>.

## How it works

![The browser sends move and zoom requests to the server, which drives the camera. Preview video goes from the camera straight to the browser.](docs/how-it-works.svg)

Linux exposes the camera's motor and zoom as standard video (V4L2) controls, and the server sets them. The preview doesn't pass through the server: the browser opens the camera itself. The container can only access video devices.

## Run it without Docker

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python server.py
```

Add `--port 8080` to change the port, or `--host 0.0.0.0` to allow other devices.

## Release a new version

Tag a commit on `main` and push the tag:

```bash
git checkout main && git pull
git tag v1.0.0
git push origin v1.0.0
```

GitHub Actions then builds the image and publishes it as `ghcr.io/mrlaki5/logitech-bcc950-remote`, tagged `1.0.0`, `1.0` and `latest`. Tags on commits outside `main` are not published.

## Problems

| Problem | Fix |
| --- | --- |
| "BCC950 not found" | Check the USB cable, then run `ls /dev/v4l/by-id/`. A name containing `BCC950` should be listed. |
| "port is already allocated" or "address already in use" | Something else is using port 8000. Stop it, or set another `PORT`. |
| "Camera access is blocked" | Allow the camera in the browser's site settings for this page. |
| No **Pop out** button | Use Chrome or Edge, and open the page at `127.0.0.1` or `localhost`. |

For anything else, check the logs with `docker logs bcc950-remote`, or `docker compose logs` if you run it from source.
