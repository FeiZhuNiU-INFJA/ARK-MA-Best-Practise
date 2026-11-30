"""在已配置的MA Chromium里按帧捕获window.renderFrame(frame)。"""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from media_frames import encode_frames


def capture(html, frames, width, height, count, fps, movie, evidence):
    html, frames, movie, evidence = map(Path, (html, frames, movie, evidence))
    html = html.resolve(strict=True)
    frames, movie, evidence = (path.resolve() for path in (frames, movie, evidence))
    if min(width, height, count) <= 0 or Fraction(fps) <= 0:
        raise ValueError("尺寸、帧数和fps须为正数")
    frames.mkdir(parents=True, exist_ok=True)
    movie.parent.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    if list(frames.glob("*.png")) or movie.exists():
        raise ValueError("新版本输出路径须为空")
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(html.resolve().as_uri(), wait_until="load")
        page.wait_for_function(
            "window.a2vReady === true && typeof window.renderFrame === 'function'")
        page.evaluate("() => document.fonts.ready")
        readiness = page.evaluate("""() => ({
          ready: window.a2vReady === true,
          fonts_status: document.fonts.status,
          render_function: typeof window.renderFrame
        })""")
        for frame in range(count):
            page.evaluate("(frame) => window.renderFrame(frame)", frame)
            page.screenshot(path=str(frames / f"{frame:06d}.png"), omit_background=True)
        browser_version = browser.version
        browser.close()
    if errors:
        raise ValueError(json.dumps(errors, ensure_ascii=False))
    measured = encode_frames(frames, movie, evidence, count, width, height, fps)
    result = {**measured, "sampled_at": datetime.now(timezone.utc).isoformat(),
        "implementation": "browser_canvas", "chromium_version": browser_version,
        "html_path": str(html.resolve()), "html_sha256": hashlib.sha256(html.read_bytes()).hexdigest(),
        "movie_path": str(movie.resolve()), "sha256": hashlib.sha256(movie.read_bytes()).hexdigest(),
        "bytes": movie.stat().st_size, "frames": count, "width": width, "height": height,
        "fps": f"{Fraction(fps).numerator}/{Fraction(fps).denominator}",
        "decode_status": "pass", "command": measured["commands"][0]["command"],
        "page_errors": errors, "readiness": readiness}
    result_path = evidence / "capture.json"
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"result_path": str(result_path), **result}, ensure_ascii=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("html", "frames", "fps", "movie", "evidence"):
        parser.add_argument("--" + name, required=True)
    for name in ("width", "height", "count"):
        parser.add_argument("--" + name, type=int, required=True)
    a = parser.parse_args()
    capture(a.html, a.frames, a.width, a.height, a.count, a.fps, a.movie, a.evidence)
