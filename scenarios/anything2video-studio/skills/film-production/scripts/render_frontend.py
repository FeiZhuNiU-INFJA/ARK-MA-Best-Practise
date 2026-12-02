#!/usr/bin/env python3
"""Render HTML/CSS/JS in Chromium using an explicit, deterministic frame clock."""
import argparse
import asyncio
import functools
import hashlib
import http.server
import importlib.metadata
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import urllib.parse

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.environ.get("A2V_BROWSER_PATH", str(Path.cwd()/".runtime/browsers")))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ffmpeg():
    return os.environ.get("FFMPEG_BINARY", "ffmpeg")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        if any(part.startswith(".") for part in Path(path).parts):
            self.send_error(403)
        elif path == "/favicon.ico":
            self.send_response(204); self.end_headers()
        else:
            super().do_GET()


async def launch(playwright, webgl):
    flags = ["--no-sandbox", "--disable-dev-shm-usage"]
    if webgl:
        flags.extend(["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    return await playwright.chromium.launch(headless=True, args=flags)


async def doctor(output, webgl=False):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser = await launch(p, webgl)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        await page.set_content('<html><body style="margin:0;background:#102425;color:#fff;font:42px sans-serif">前端渲染实际预检<svg width="200" height="140"><circle cx="70" cy="70" r="45" fill="#54dac2"/></svg></body></html>')
        await page.evaluate("document.fonts.ready")
        if webgl:
            await page.evaluate("""() => {
                const canvas = document.createElement('canvas');
                canvas.width = 160;
                canvas.height = 90;
                document.body.append(canvas);
                const gl = canvas.getContext('webgl2', {preserveDrawingBuffer: true});
                if (!gl) throw Error('Chromium 无法创建 WebGL2 上下文');
                gl.clearColor(0, 1, 0, 1);
                gl.clear(gl.COLOR_BUFFER_BIT);
                const pixel = new Uint8Array(4);
                gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
                if (pixel.join() !== '0,255,0,255') throw Error('WebGL2 像素预检失败');
            }""")
        png = await page.screenshot()
        output = Path(output).resolve(); output.parent.mkdir(parents=True, exist_ok=True)
        preview = output.with_suffix(".png"); preview.write_bytes(png)
        subprocess.run([ffmpeg(), "-version"], capture_output=True, check=True)
        report = {"schema_version": 1, "backend": "html_browser", "ready": True, "browser": "chromium", "browser_version": browser.version, "playwright_version": importlib.metadata.version("playwright"), "frame_clock": "integer_frame", "actual_render_sha256": digest(png), "preview_basename": preview.name}
        if webgl:
            report["webgl2"] = True
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        await browser.close()
        return report


async def render(args):
    from playwright.async_api import async_playwright
    html = args.html.resolve(); root = html.parent
    if not html.is_file():
        raise ValueError("HTML entry does not exist")
    if args.width <= 0 or args.height <= 0 or args.width % 2 or args.height % 2 or not 1 <= args.fps <= 120:
        raise ValueError("Use positive even canvas and fps 1..120")
    start = args.frame if args.command == "preview" else args.start_frame
    count = 1 if args.command == "preview" else args.frames
    total = args.total_frames or start+count
    if start < 0 or count < 1 or start+count > total:
        raise ValueError("Frame range lies outside total_frames")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_address[1]}"
    url = origin+"/"+urllib.parse.quote(html.name)
    assets = {html.name}; failures = []
    context = {"fps": args.fps, "width": args.width, "height": args.height, "totalFrames": total}
    output = args.output.resolve(); output.parent.mkdir(parents=True, exist_ok=True)

    async def setup(browser):
        page = await browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
        page.on("pageerror", lambda e: failures.append(str(e)))

        async def route(request_route):
            address = request_route.request.url
            if address.startswith(("data:", "blob:")):
                await request_route.continue_(); return
            if not address.startswith(origin+"/"):
                failures.append("External network dependency in render: "+str(urllib.parse.urlparse(address).hostname))
                await request_route.abort(); return
            name = urllib.parse.unquote(urllib.parse.urlparse(address).path).lstrip("/")
            if name != "favicon.ico":
                assets.add(name)
            await request_route.continue_()

        await page.route("**/*", route)
        page.on("response", lambda response: failures.append("Missing local asset: "+urllib.parse.urlparse(response.url).path) if response.status >= 400 else None)
        await page.goto(url, wait_until="networkidle")
        await page.evaluate("async () => { await document.fonts.ready; if ([...document.fonts].some(f=>f.status==='error')) throw Error('Declared frontend font failed to load'); await Promise.all([...document.images].map(i => i.decode())); if (typeof window.renderFrame !== 'function') throw Error('Define window.renderFrame(frame, context)'); }")
        return page

    async def frame(page, number):
        await page.evaluate("async ([f,c]) => { window.__A2V_FRAME__=f; await window.renderFrame(f,c); }", [number, context])
        return await page.screenshot(type="png", animations="allow")

    try:
        async with async_playwright() as p:
            browser = await launch(p, args.webgl)
            page = await setup(browser)
            # Seeking backwards must reproduce identical visible state. Timers and
            # unpaused CSS animations fail this preflight rather than becoming video.
            check = start+min(count-1, max(0, count//2))
            first = await frame(page, check)
            await frame(page, start)
            second = await frame(page, check)
            if first != second:
                raise ValueError("renderFrame is not deterministic; pause/seek animations and derive state from frame")
            if failures:
                raise ValueError("; ".join(failures[:3]))
            if args.command == "preview":
                output.write_bytes(await frame(page, start))
            else:
                await page.close()
                workers = min(max(1, args.workers), 8, count)
                stride = math.ceil(count/workers)
                with tempfile.TemporaryDirectory(prefix="frontend-frames-") as temp:
                    parts = []

                    async def chunk(a, b, index):
                        worker = await setup(browser)
                        part = Path(temp)/f"part-{index:03}.mp4"
                        process = subprocess.Popen([ffmpeg(), "-y", "-v", "error", "-f", "image2pipe", "-vcodec", "png", "-framerate", str(args.fps), "-i", "-", "-an", "-c:v", "libx264", "-threads", str(max(1, 16//workers)), "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(part)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
                        try:
                            for n in range(a, b):
                                png = await frame(worker, n)
                                await asyncio.to_thread(process.stdin.write, png)
                            process.stdin.close()
                            error = await asyncio.to_thread(process.stderr.read)
                            code = await asyncio.to_thread(process.wait)
                            if code:
                                raise RuntimeError(error.decode(errors="replace")[-800:])
                        finally:
                            if process.poll() is None:
                                process.kill(); process.wait()
                            await worker.close()
                        return part

                    parts = await asyncio.gather(*(chunk(start+i, min(start+count, start+i+stride), index) for index, i in enumerate(range(0, count, stride))))
                    playlist = Path(temp)/"concat.txt"
                    playlist.write_text("".join(f"file '{p.name}'\n" for p in parts))
                    result = subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(playlist), "-c", "copy", "-movflags", "+faststart", str(output)], capture_output=True, text=True)
                    if result.returncode:
                        raise RuntimeError(result.stderr[-800:])
            version = browser.version
            await browser.close()
        if failures:
            raise ValueError("; ".join(failures[:3]))
        if args.command == "render":
            info = json.loads(subprocess.run([os.environ.get("FFPROBE_BINARY", "ffprobe"), "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(output)], capture_output=True, text=True, check=True).stdout)
            stream = next(s for s in info["streams"] if s.get("codec_type") == "video")
            if int(stream["nb_read_frames"]) != count or stream["width"] != args.width or stream["height"] != args.height or abs(float(info["format"]["duration"])-count/args.fps) > 1/args.fps:
                raise ValueError("Rendered video does not match requested canvas/frame range")
            subprocess.run([ffmpeg(), "-v", "error", "-xerror", "-i", str(output), "-f", "null", "-"], capture_output=True, check=True)
        sources = []
        for name in sorted(assets):
            path = (root/name).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("Missing or nonportable frontend source: "+name)
            sources.append({"path": name, "sha256": digest(path.read_bytes())})
        report = {"schema_version": 1, "backend": "html_browser", "status": "completed", "entry": html.name, "width": args.width, "height": args.height, "fps": args.fps, "start_frame": start, "frames": count, "total_frames": total, "browser_version": version, "playwright_version": importlib.metadata.version("playwright"), "frame_clock": "integer_frame", "determinism_probe_pass": True, "offline_assets_only": True, "sources": sources, "output_basename": output.name, "output_sha256": digest(output.read_bytes())}
        if args.webgl:
            report["webgl2"] = True
        output.with_suffix(output.suffix+".render.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
        return report
    finally:
        server.shutdown(); server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor"); d.add_argument("--output", type=Path, required=True)
    d.add_argument("--webgl", action="store_true", help="检查无显示环境的 WebGL2 出图")
    for command in ("preview", "render"):
        s = sub.add_parser(command); s.add_argument("--html", type=Path, required=True); s.add_argument("--output", type=Path, required=True)
        s.add_argument("--width", type=int, default=1920); s.add_argument("--height", type=int, default=1080); s.add_argument("--fps", type=float, help="Output fps (default: manifest.json fps in the project directory, otherwise 30)"); s.add_argument("--total-frames", type=int)
        s.add_argument("--workers", type=int, default=4)
        s.add_argument("--webgl", action="store_true", help="启用 Chromium 的软件 WebGL2 渲染")
        s.add_argument("--frame", type=int, default=0) if command == "preview" else (s.add_argument("--frames", type=int, required=True), s.add_argument("--start-frame", type=int, default=0))
    args = parser.parse_args()
    try:
        if args.command != "doctor" and args.fps is None:
            manifest = Path("manifest.json")
            args.fps = json.loads(manifest.read_text())["fps"] if manifest.is_file() else 30
        result = asyncio.run(doctor(args.output, args.webgl) if args.command == "doctor" else render(args))
        print(json.dumps({k: result[k] for k in ("backend", "ready", "status", "browser_version", "frames", "output_sha256") if k in result}, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"status": "failed", "error_type": type(e).__name__, "message": str(e)[:500]}, ensure_ascii=False)); raise SystemExit(1)
