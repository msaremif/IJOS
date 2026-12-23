"""Interactive region selection, without a GUI toolkit and without a network.

The methodology asks for graphical region selection where practical, so the
operator never has to calculate pixel coordinates by hand. This machine has no
tkinter, no PIL and no OpenCV, so the usual approaches are unavailable.

Instead a single-page picker is served from the standard library's HTTP server,
bound to the loopback interface only, and opened in the operator's browser. They
drag a rectangle over an extracted frame and the coordinates are posted back to
the waiting process.

Privacy properties, which matter because the frame being displayed is unredacted
sensitive material:

* The socket is bound to 127.0.0.1 explicitly. It is never reachable off-host.
* The port is ephemeral and the server exits as soon as a region is submitted.
* A single-use random token is required in the path, so another local process
  cannot fetch the frame by guessing the URL.
* The page references no external resource: no CDN, no font, no analytics. The
  browser makes no request anywhere except to this loopback port.
* Nothing is written to disk by the picker.
"""

from __future__ import annotations

import base64
import http.server
import json
import logging
import secrets
import socket
import threading
import webbrowser
from pathlib import Path
from typing import Any, Final

from .errors import GeometryError, SafetyError
from .geometry import Rect

__all__ = ["pick_region", "PICKER_TIMEOUT"]

logger = logging.getLogger(__name__)

PICKER_TIMEOUT: Final[float] = 600.0
_LOOPBACK: Final[str] = "127.0.0.1"


_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Select region to redact</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body { margin: 0; font: 14px -apple-system, BlinkMacSystemFont, sans-serif;
         background: #14161a; color: #e8eaed; display: flex; flex-direction: column;
         min-height: 100vh; }
  header { padding: 12px 16px; border-bottom: 1px solid #2c3038; display: flex;
           gap: 16px; align-items: center; flex-wrap: wrap; }
  h1 { font-size: 14px; font-weight: 600; margin: 0; }
  .hint { color: #9aa0a6; }
  main { flex: 1; padding: 16px; display: flex; justify-content: center;
         align-items: flex-start; overflow: auto; }
  #stage { position: relative; line-height: 0; cursor: crosshair;
           max-width: 100%; }
  #frame { max-width: 100%; height: auto; display: block;
           border: 1px solid #2c3038; }
  #box { position: absolute; border: 2px solid #ff5252;
         background: rgba(255,82,82,0.22); pointer-events: none; display: none; }
  footer { padding: 12px 16px; border-top: 1px solid #2c3038; display: flex;
           gap: 12px; align-items: center; flex-wrap: wrap; }
  code { background: #21242b; padding: 3px 7px; border-radius: 4px;
         font: 13px ui-monospace, SFMono-Regular, Menlo, monospace; }
  button { font: inherit; font-weight: 600; padding: 8px 16px; border-radius: 6px;
           border: 1px solid #3c4149; background: #21242b; color: #e8eaed;
           cursor: pointer; }
  button.primary { background: #2d6cdf; border-color: #2d6cdf; color: #fff; }
  button:disabled { opacity: 0.45; cursor: not-allowed; }
  #done { display: none; }
</style>
</head>
<body>
<header>
  <h1>Select the region to redact</h1>
  <span class="hint">__DESCRIPTION__</span>
  <span class="hint">Frame at __TIMESTAMP__ &middot; __WIDTH__&times;__HEIGHT__ displayed pixels</span>
</header>
<main>
  <div id="stage">
    <img id="frame" src="__IMAGE__" alt="Video frame" draggable="false">
    <div id="box"></div>
  </div>
</main>
<footer>
  <span>Region: <code id="readout">drag on the frame</code></span>
  <button id="reset">Clear</button>
  <button id="submit" class="primary" disabled>Use this region</button>
  <span id="done" class="hint">Submitted. You can close this tab.</span>
</footer>
<script>
(function () {
  var img = document.getElementById('frame');
  var stage = document.getElementById('stage');
  var box = document.getElementById('box');
  var readout = document.getElementById('readout');
  var submit = document.getElementById('submit');
  var reset = document.getElementById('reset');
  var start = null, current = null;

  // The image may be scaled down to fit the window. Every coordinate reported
  // to the server is converted back to natural (displayed-frame) pixels.
  function scale() {
    return img.naturalWidth / img.clientWidth;
  }

  function toNatural(r) {
    var s = scale();
    var x = Math.round(r.x * s), y = Math.round(r.y * s);
    var w = Math.round(r.w * s), h = Math.round(r.h * s);
    x = Math.max(0, Math.min(x, img.naturalWidth - 2));
    y = Math.max(0, Math.min(y, img.naturalHeight - 2));
    w = Math.max(2, Math.min(w, img.naturalWidth - x));
    h = Math.max(2, Math.min(h, img.naturalHeight - y));
    return { x: x, y: y, width: w, height: h };
  }

  function localPoint(ev) {
    var rect = img.getBoundingClientRect();
    return {
      x: Math.max(0, Math.min(ev.clientX - rect.left, rect.width)),
      y: Math.max(0, Math.min(ev.clientY - rect.top, rect.height))
    };
  }

  function draw() {
    if (!current) { box.style.display = 'none'; return; }
    box.style.display = 'block';
    box.style.left = current.x + 'px';
    box.style.top = current.y + 'px';
    box.style.width = current.w + 'px';
    box.style.height = current.h + 'px';
    var n = toNatural(current);
    readout.textContent = 'x=' + n.x + ' y=' + n.y +
                          ' w=' + n.width + ' h=' + n.height;
    submit.disabled = (n.width < 2 || n.height < 2);
  }

  stage.addEventListener('pointerdown', function (ev) {
    ev.preventDefault();
    start = localPoint(ev);
    current = { x: start.x, y: start.y, w: 0, h: 0 };
    draw();
  });

  stage.addEventListener('pointermove', function (ev) {
    if (!start) return;
    var p = localPoint(ev);
    current = {
      x: Math.min(start.x, p.x), y: Math.min(start.y, p.y),
      w: Math.abs(p.x - start.x), h: Math.abs(p.y - start.y)
    };
    draw();
  });

  window.addEventListener('pointerup', function () { start = null; });

  reset.addEventListener('click', function () {
    current = null; start = null; submit.disabled = true;
    readout.textContent = 'drag on the frame';
    draw();
  });

  submit.addEventListener('click', function () {
    if (!current) return;
    submit.disabled = true;
    fetch('__SUBMIT_URL__', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(toNatural(current))
    }).then(function () {
      document.getElementById('done').style.display = 'inline';
      submit.style.display = 'none';
      reset.style.display = 'none';
    }).catch(function (e) {
      readout.textContent = 'submit failed: ' + e;
      submit.disabled = false;
    });
  });
})();
</script>
</body>
</html>
"""


class _PickerState:
    """Shared slot for the selected rectangle."""

    __slots__ = ("rect", "event", "error")

    def __init__(self) -> None:
        self.rect: Rect | None = None
        self.error: str | None = None
        self.event = threading.Event()


def _build_handler(
    token: str, page: bytes, state: _PickerState
) -> type[http.server.BaseHTTPRequestHandler]:
    page_path = f"/{token}/"
    submit_path = f"/{token}/region"

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "video-redact-picker"
        sys_version = ""

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            logger.debug("picker: " + format, *args)

        def _send(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            # The page is fully self-contained; forbid any outbound request.
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
                "script-src 'unsafe-inline'; connect-src 'self'",
            )
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
            if self.path in (page_path, page_path.rstrip("/")):
                self._send(200, page, "text/html; charset=utf-8")
                return
            self._send(404, b"not found", "text/plain; charset=utf-8")

        def do_POST(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
            if self.path != submit_path:
                self._send(404, b"not found", "text/plain; charset=utf-8")
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0 or length > 4096:
                self._send(400, b"bad length", "text/plain; charset=utf-8")
                return

            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
                state.rect = Rect(
                    x=int(payload["x"]),
                    y=int(payload["y"]),
                    width=int(payload["width"]),
                    height=int(payload["height"]),
                )
            except (ValueError, KeyError, TypeError, GeometryError) as exc:
                state.error = f"Invalid region from picker: {exc}"
                self._send(400, b"invalid region", "text/plain; charset=utf-8")
                state.event.set()
                return

            self._send(200, b'{"ok":true}', "application/json")
            state.event.set()

    return Handler


def pick_region(
    frame_png: Path,
    *,
    frame_width: int,
    frame_height: int,
    timestamp_label: str,
    description: str = "",
    timeout: float = PICKER_TIMEOUT,
    open_browser: bool = True,
) -> Rect:
    """Show a frame in the browser and return the rectangle the operator drags.

    Args:
        frame_png: an extracted still, embedded into the page as a data URI.
        frame_width: displayed-frame width, for the on-page label.
        frame_height: displayed-frame height, for the on-page label.
        timestamp_label: human-readable time of the frame.
        description: what the operator is looking for, shown in the header.
        timeout: seconds to wait before giving up.
        open_browser: set False in tests, or when the URL should be opened by hand.

    Returns:
        The selected rectangle in displayed-frame pixel coordinates.

    Raises:
        SafetyError: the frame is missing, or no region was submitted in time.
    """
    frame_png = Path(frame_png)
    if not frame_png.is_file():
        raise SafetyError(f"Frame image for the picker does not exist: {frame_png}")

    image_bytes = frame_png.read_bytes()
    data_uri = "data:image/png;base64," + base64.b64encode(image_bytes).decode("ascii")

    token = secrets.token_urlsafe(24)
    state = _PickerState()

    page_text = (
        _PAGE.replace("__IMAGE__", data_uri)
        .replace("__SUBMIT_URL__", f"/{token}/region")
        .replace("__WIDTH__", str(frame_width))
        .replace("__HEIGHT__", str(frame_height))
        .replace("__TIMESTAMP__", _escape(timestamp_label))
        .replace("__DESCRIPTION__", _escape(description))
    )
    handler = _build_handler(token, page_text.encode("utf-8"), state)

    # Bind to loopback with an ephemeral port. Never 0.0.0.0.
    server = http.server.ThreadingHTTPServer((_LOOPBACK, 0), handler)
    server.daemon_threads = True
    host, port = server.server_address[0], server.server_address[1]
    if str(host) != _LOOPBACK:
        server.server_close()
        raise SafetyError(
            f"Picker refused to start: socket bound to {host} rather than "
            f"{_LOOPBACK}. It must not be reachable off this machine."
        )

    url = f"http://{_LOOPBACK}:{port}/{token}/"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        logger.info("Region picker ready. If it did not open, visit: %s", url)
        if open_browser:
            try:
                webbrowser.open(url)
            except (OSError, webbrowser.Error):
                logger.warning("Could not open a browser automatically. Open: %s", url)

        if not state.event.wait(timeout=timeout):
            raise SafetyError(
                f"No region was selected within {timeout:.0f}s. Nothing was "
                f"changed. Re-run, or supply coordinates with --rect."
            )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)

    if state.error is not None:
        raise SafetyError(state.error)
    if state.rect is None:
        raise SafetyError("The picker returned no region.")

    logger.info("Region selected: %s", state.rect)
    return state.rect


def _escape(text: str) -> str:
    """Minimal HTML-text escaping for the header labels."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def free_port() -> int:
    """Return an unused loopback port. Used by tests."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((_LOOPBACK, 0))
        return int(sock.getsockname()[1])
