# BCC950 remote

Turn, tilt and zoom a Logitech BCC950 ConferenceCam from your browser.

![The remote in a browser window, with the pop-out window beside it](docs/hero.png)

## Quick start

Needs Linux and Docker Engine.

```bash
docker run -d --name bcc950-remote --restart unless-stopped \
  -p 127.0.0.1:8000:8000 \
  -v /dev:/host/dev:ro \
  --device-cgroup-rule 'c 81:* rw' \
  -e 'DEVICE_GLOB=/host/dev/v4l/by-id/*BCC950*-video-index0' \
  --cap-drop ALL --security-opt no-new-privileges --read-only \
  ghcr.io/mrlaki5/logitech-bcc950-remote:latest
```

Open <http://127.0.0.1:8000>. To remove it, run `docker rm -f bcc950-remote`.

## Use

- **Move:** hold an arrow button or arrow key. Tap for small moves.
- **Zoom:** hold `+` or `−`.
- **Show preview:** only works when no other program is using the camera.
- **Pop out:** keeps the remote on top of other windows (Chrome and Edge).

![The page with preview off, preview on, camera in use, and dark mode](docs/states.png)

## Run from source

```bash
docker compose up -d --build
```

To change the port or allow other devices on your network, run `cp .env.example .env` and edit `.env`. There is no login. Preview and pop-out only work on the PC running the remote.

## API

| Request | Effect |
| --- | --- |
| `POST /api/move/{left,right,up,down}` | Moves for up to half a second |
| `POST /api/stop` | Stops moving |
| `POST /api/zoom/{in,out}` | Zooms one step |
| `GET /api/status` | Returns the zoom level (100 to 500) |

`left` and `right` are the camera's own directions, the opposite of the buttons on the page.

## Release

```bash
git tag v1.0.0
git push origin v1.0.0
```

Tags on `main` are built and published to `ghcr.io/mrlaki5/logitech-bcc950-remote`.
