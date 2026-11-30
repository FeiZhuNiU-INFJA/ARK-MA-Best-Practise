# 预装明确版本的制作依赖；正常制作阶段不再下载字体、浏览器或包。
export PATH="$(dirname "$A2V_PYTHON"):$PATH"
"$A2V_PYTHON" -m pip install --index-url https://mirrors.volces.com/pypi/simple manim==0.19.0
mkdir -p "$A2V_NODE_RUNTIME" "$A2V_FONT_DIR"
npm install --prefix "$A2V_NODE_RUNTIME" --registry=https://registry.npmmirror.com --save-exact node@24.22.3 three@0.187.0 react@19.3.1 react-dom@19.3.1 remotion@4.0.545 @remotion/bundler@4.0.545 @remotion/renderer@4.0.545
export PATH="$A2V_NODE_RUNTIME/node_modules/.bin:$(dirname "$A2V_PYTHON"):$PATH"
"$A2V_PYTHON" <<'A2V_RENDERER_SETUP'
from datetime import datetime, timezone
from fontTools.ttLib import TTCollection, TTFont
from importlib.metadata import version
import hashlib
import json
import os
from pathlib import Path
import subprocess
from playwright.sync_api import sync_playwright

out = Path(os.environ["A2V_OUTPUT_DIR"]) / "source/evidence/environment"
font_dir = Path(os.environ["A2V_FONT_DIR"])
fonts = []
for weight in ("Regular", "Bold"):
    source = Path("/usr/share/fonts/opentype/noto") / f"NotoSansCJK-{weight}.ttc"
    collection = TTCollection(source)
    selected = [font for font in collection.fonts
                if font["name"].getDebugName(6) == f"NotoSansCJKsc-{weight}"]
    if len(selected) != 1:
        raise ValueError(f"中文字体face选择不唯一: {source}")
    target = font_dir / f"NotoSansCJKsc-{weight}.otf"
    selected[0].save(target)
    font = TTFont(target)
    sample = "忙到现在水喝了吗先喝口水再接着忙清爽动起来设计网站"
    missing = sorted(set(sample) - {chr(key) for key in font.getBestCmap()})
    if missing:
        raise ValueError(f"中文字体缺字: {missing}")
    fonts.append({"path": str(target), "source": str(source),
                  "family": font["name"].getDebugName(1), "weight": weight,
                  "postscript_name": font["name"].getDebugName(6),
                  "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                  "bytes": target.stat().st_size, "sample": sample,
                  "glyph_coverage": "pass",
                  "license_ref": "/usr/share/doc/fonts-noto-cjk/copyright"})
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=[
        "--no-sandbox", "--enable-webgl", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    page = browser.new_page()
    page.set_content("<canvas id='c'></canvas>")
    webgl = page.evaluate("""() => {
      const gl = document.getElementById('c').getContext('webgl2');
      if (!gl) throw new Error('WebGL2 context unavailable');
      gl.clearColor(0.1,0.3,0.6,1); gl.clear(gl.COLOR_BUFFER_BIT);
      const p = new Uint8Array(4);
      gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);
      if (p[2] < 100) throw new Error('WebGL pixel not rendered');
      return {version:gl.getParameter(gl.VERSION),pixel:[...p]};
    }""")
    browser_version = browser.version
    browser.close()
node_root = Path(os.environ["A2V_NODE_RUNTIME"])
script = node_root / "inspect-renderers.mjs"
script.write_text("""
import {ensureBrowser} from '@remotion/renderer';
import * as renderer from '@remotion/renderer';
import * as bundler from '@remotion/bundler';
import fs from 'node:fs';
const browser = await ensureBrowser({logLevel:'info'});
const packages = Object.fromEntries(
 ['node','three','react','react-dom','remotion','@remotion/bundler','@remotion/renderer']
 .map(name => [name, JSON.parse(fs.readFileSync(new URL(`./node_modules/${name}/package.json`,import.meta.url))).version]));
fs.writeFileSync(process.argv[2],JSON.stringify({node:process.version,packages,
 browser, renderer_exports:Object.keys(renderer),bundler_exports:Object.keys(bundler)},null,2));
""")
node_path = node_root / "node_modules/node/bin/node"
subprocess.run([str(node_path), str(script), str(out / "node-renderers.json")], check=True)
report = {"observed_at": datetime.now(timezone.utc).isoformat(), "status": "ready",
          "fonts": fonts, "manim_version": version("manim"),
          "webgl2": webgl, "chromium_version": browser_version,
          "node": json.loads((out / "node-renderers.json").read_text()),
          "scope": "installed_dependencies_glyph_coverage_browser_pixels_not_production_video"}
(out / "renderer-capabilities.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
A2V_RENDERER_SETUP
