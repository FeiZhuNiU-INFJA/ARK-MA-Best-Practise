"""在MA通过受限本地HTTP加载模块，以指定帧捕获Canvas/Three/WebGL。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import threading
from urllib.parse import quote, unquote, urlsplit

from playwright.sync_api import sync_playwright
from media_frames import encode_frames, measure_rgba_frames


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("html", "frames", "evidence"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--project-root", type=Path)
    p.add_argument("--movie", type=Path)
    p.add_argument("--model-glb", type=Path)
    p.add_argument("--output-mode", choices=["h264", "rgba_sequence"], default="h264")
    for name in ("width", "height", "count"):
        p.add_argument("--" + name, type=int, required=True)
    p.add_argument("--fps", required=True)
    p.add_argument("--implementation", choices=["browser_canvas", "three_webgl", "browser_webgl"], required=True)
    a = p.parse_args()
    if Fraction(a.fps) <= 0 or min(a.width, a.height, a.count) <= 0:
        raise ValueError("尺寸、帧数和fps须为正数")
    if a.output_mode == "h264" and a.movie is None:
        raise ValueError("H.264主片须明确--movie")
    source = a.html.resolve(strict=True)
    root = a.project_root.resolve(strict=True) if a.project_root is not None else source.parent
    if not root.is_dir() or not source.is_relative_to(root):
        raise ValueError("--html须属于显式--project-root工程资源根")
    modules = Path(os.environ["A2V_NODE_RUNTIME"]).resolve(strict=True) / "node_modules"
    a.frames.mkdir(parents=True, exist_ok=True)
    a.evidence.mkdir(parents=True, exist_ok=True)
    if list(a.frames.glob("*.png")) or a.movie is not None and a.movie.exists():
        raise ValueError("新版本输出路径须为空")
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            mount = modules if path.startswith("/_a2v_modules/") else root
            relative = path[len("/_a2v_modules/"):] if mount == modules else path.lstrip("/")
            actual = (mount / relative).resolve()
            if not actual.is_relative_to(mount) or not actual.is_file():
                requests.append({"url_path": path, "status": 404})
                self.send_error(404)
                return
            data = actual.read_bytes()
            requests.append({"path": str(actual), "bytes": len(data),
                             "sha256": hashlib.sha256(data).hexdigest()})
            self.send_response(200)
            mime = mimetypes.guess_type(actual.name)[0] or "application/octet-stream"
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    errors, console_errors = [], []
    readiness = None
    declared_spec = None
    canvas_report = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=[
                "--no-sandbox", "--enable-webgl", "--use-gl=angle",
                "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
            page = browser.new_page(viewport={"width": a.width, "height": a.height},
                                    device_scale_factor=1)
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            url = (f"http://127.0.0.1:{server.server_port}/"
                   + quote(source.relative_to(root).as_posix(), safe="/"))
            response = page.goto(url, wait_until="load")
            if response is None or response.status != 200:
                raise ValueError("主工程HTTP加载失败")
            page.wait_for_function(
                "window.a2vReady === true && typeof window.renderFrame === 'function'")
            page.evaluate("() => document.fonts.ready")
            readiness = page.evaluate("""() => ({
              ready: window.a2vReady === true,
              fonts_status: document.fonts.status,
              render_function: typeof window.renderFrame
            })""")
            declared_spec = page.evaluate("() => window.a2vSpec ?? null")
            if declared_spec is not None:
                if not isinstance(declared_spec, dict):
                    raise ValueError("a2vSpec须为明确width/height/count/fps的对象")
                for key, expected in (("width", a.width), ("height", a.height), ("count", a.count)):
                    if type(declared_spec.get(key)) is not int or declared_spec[key] != expected:
                        raise ValueError(f"a2vSpec.{key}与正式捕获规格不一致")
                declared_fps = declared_spec.get("fps")
                if not isinstance(declared_fps, str) or Fraction(declared_fps) != Fraction(a.fps):
                    raise ValueError("a2vSpec.fps与正式捕获规格不一致")
            if a.implementation == "browser_canvas":
                canvas_report = page.evaluate("""() => {
                  const canvas=document.querySelector('canvas');
                  if(!canvas) throw new Error('实际工程没有canvas');
                  const context=canvas.getContext('2d');
                  if(!context) throw new Error('实际工程没有Canvas2D context');
                  const box=canvas.getBoundingClientRect();
                  const attributes=typeof context.getContextAttributes==='function'
                    ?context.getContextAttributes():null;
                  return {width:canvas.width,height:canvas.height,
                    css_width:box.width,css_height:box.height,context:'2d',
                    context_attributes:attributes,device_pixel_ratio:devicePixelRatio};
                }""")
                if (canvas_report["width"], canvas_report["height"]) != (a.width, a.height):
                    raise ValueError("Canvas drawing buffer与正式捕获尺寸不一致")
                if (canvas_report["css_width"], canvas_report["css_height"]) != (a.width, a.height):
                    raise ValueError("Canvas CSS尺寸与正式捕获尺寸不一致")
            for frame in range(a.count):
                page.evaluate("(frame) => window.renderFrame(frame)", frame)
                if errors or console_errors:
                    raise ValueError(json.dumps({"page_errors": errors, "console_errors": console_errors}))
                page.screenshot(path=str(a.frames / f"{frame:06d}.png"), omit_background=True)
            observed = page.evaluate("() => window.a2vEvidence || null")
            model_report = None
            if a.model_glb is not None:
                if a.model_glb.exists():
                    raise ValueError("模型输出须为未占用的新版本路径")
                page.wait_for_function("typeof window.a2vExportGLB === 'function'")
                # 同一实际场景导出，返回字节不依赖浏览器下载或授权外路径。
                encoded = page.evaluate("""async () => {
                  const value=await window.a2vExportGLB();
                  const bytes=new Uint8Array(value);
                  if(bytes.length<20) throw new Error('GLB为空');
                  let text='';
                  for(let i=0;i<bytes.length;i+=32768)
                    text+=String.fromCharCode(...bytes.subarray(i,i+32768));
                  return btoa(text);
                }""")
                import base64
                import struct
                data = base64.b64decode(encoded, validate=True)
                magic, version, length = struct.unpack("<4sII", data[:12])
                if magic != b"glTF" or version != 2 or length != len(data):
                    raise ValueError("导出不是完整GLB2容器")
                json_length, json_kind = struct.unpack("<II", data[12:20])
                if json_kind != 0x4E4F534A:
                    raise ValueError("GLB缺JSON首块")
                model_json = json.loads(data[20:20+json_length])
                if not model_json.get("meshes") or not model_json.get("accessors"):
                    raise ValueError("GLB缺真实mesh/accessor")
                a.model_glb.parent.mkdir(parents=True, exist_ok=True)
                a.model_glb.write_bytes(data)
                model_report = {"path": str(a.model_glb.resolve()), "bytes": len(data),
                                "sha256": hashlib.sha256(data).hexdigest(),
                                "meshes": len(model_json["meshes"]),
                                "accessors": len(model_json["accessors"]),
                                "validation_scope": "GLB2容器/真实mesh与accessor；造型质量另作视觉观察"}
            if a.implementation != "browser_canvas":
                webgl = page.evaluate("""() => {
                  const canvas=document.querySelector('canvas');
                  const gl=canvas && (canvas.getContext('webgl2')||canvas.getContext('webgl'));
                  if(!gl) throw new Error('实际工程没有WebGL context');
                  const ext=gl.getExtension('WEBGL_debug_renderer_info');
                  return {version:gl.getParameter(gl.VERSION),
                    renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):null};
                }""")
            else:
                webgl = None
            browser_version = browser.version
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        (a.evidence / "browser-events.json").write_text(json.dumps({
            "page_errors": errors, "console_errors": console_errors,
            "readiness": readiness, "declared_spec": declared_spec,
            "canvas": canvas_report,
            "project_root": str(root), "html_path": str(source),
            "loaded_files": requests}, ensure_ascii=False, indent=2)+"\n")
    if a.output_mode == "rgba_sequence":
        expected = [a.frames / f"{frame:06d}.png" for frame in range(a.count)]
        if sorted(a.frames.glob("*.png")) != expected:
            raise ValueError("RGBA帧号或数量不完整")
        measured = measure_rgba_frames(expected, a.evidence, a.width, a.height, a.fps)
    else:
        measured = encode_frames(a.frames, a.movie, a.evidence, a.count, a.width, a.height, a.fps)
    result = {"observed_at": datetime.now(timezone.utc).isoformat(),
              "implementation": a.implementation, "source": str(source),
              "project_root": str(root),
              "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "chromium_version": browser_version, "webgl": webgl,
              "project_evidence": observed, "readiness": readiness,
              "declared_spec": declared_spec, "canvas": canvas_report, **measured}
    result["model_glb"] = model_report
    path = a.evidence / "capture-result.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")
    print(json.dumps({"result_path": str(path), **result}, ensure_ascii=False))


if __name__ == "__main__":
    main()
