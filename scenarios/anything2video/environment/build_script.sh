# 候选环境：复用v073完整预构建，增加GIS浏览器包及其真实静态资源合同。
set -eu
export A2V_WORK_DIR=/workspace/anything2video
export A2V_OUTPUT_DIR=/workspace/anything2video/runtime-build
export A2V_PYTHON=/opt/python/bin/python3
export A2V_NODE_RUNTIME=/workspace/anything2video/node-runtime
export A2V_NODE=/workspace/anything2video/tools/node-v24.22.3-linux-x64/bin/node
export A2V_BLENDER=/workspace/anything2video/tools/blender-4.5.16-linux-x64/blender
export A2V_BLENDER_CAPABILITIES=/workspace/anything2video/runtime-build/source/evidence/environment/blender-capabilities.json
export A2V_FONT_DIR=/workspace/anything2video/fonts
export PLAYWRIGHT_BROWSERS_PATH=/workspace/anything2video/browsers
export OMP_NUM_THREADS=16
mkdir -p "$A2V_OUTPUT_DIR/source/evidence/environment" "$A2V_FONT_DIR"
export PATH="$(dirname "$A2V_PYTHON"):$PATH"
"$A2V_PYTHON" > "$A2V_OUTPUT_DIR/build.log" 2>&1 <<'A2V_FIXED_RUNTIME' || { status=$?; tail -n 30 "$A2V_OUTPUT_DIR/build.log" >&2; exit "$status"; }
from datetime import datetime, timezone
from importlib import metadata
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time
import uuid
import requests

root = Path(os.environ["A2V_WORK_DIR"])
build = root / "runtime-build"
evidence = build / "source/evidence/environment"
tools = root / "tools"
tools.mkdir(exist_ok=True)
started = time.perf_counter()
stages = []

def now():
    return datetime.now(timezone.utc).isoformat()

def stage(name, action):
    begin = time.perf_counter()
    print(json.dumps({"stage": name, "state": "start", "at": now()}), flush=True)
    value = action()
    row = {"stage": name, "state": "pass", "seconds": time.perf_counter() - begin,
           "finished_at": now()}
    stages.append(row)
    print(json.dumps(row), flush=True)
    return value

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

expected_python = {
    "Pillow": "11.3.0", "numpy": "2.2.6", "websockets": "15.0.1",
    "jsonschema": "4.25.1", "playwright": "1.55.0", "fonttools": "4.59.2",
    "requests": "2.32.5", "manim": "0.19.0", "opencv-python-headless": "4.12.0.88",
}
expected_node = {
    "three": "0.187.0", "react": "19.3.1", "react-dom": "19.3.1",
    "remotion": "4.0.545", "@remotion/bundler": "4.0.545",
    "@remotion/renderer": "4.0.545", "@react-three/fiber": "9.8.2",
    "@react-three/drei": "10.7.9", "@babylonjs/core": "9.37.1",
    "playcanvas": "2.24.2", "ogl": "1.0.11", "@splinetool/runtime": "2.0.201",
    "@dimforge/rapier3d-compat": "0.21.0", "cannon-es": "0.20.0",
    "maplibre-gl": "5.24.1", "cesium": "1.147.0", "@turf/turf": "7.4.0",
}
packages = {name: metadata.version(name) for name in expected_python}
if packages != expected_python:
    raise ValueError("Environment原生预装Python包版本不符")

runtime = Path(os.environ["A2V_NODE_RUNTIME"])
def prepare_modules():
    native = Path(subprocess.run(["npm", "root", "-g"], check=True, text=True,
                               capture_output=True).stdout.strip()).resolve(strict=True)
    observed = {name: json.loads((native / name / "package.json").read_text())["version"]
                for name in expected_node}
    if observed != expected_node:
        raise ValueError("Environment原生预装npm包版本不符")
    runtime.mkdir()
    shutil.copytree(native, runtime / "node_modules", symlinks=False)
    write(runtime / "package.json", {"name": "a2v-preinstalled-runtime", "private": True,
                                    "dependencies": observed})
    write(runtime / "installed-packages.json", {
        "contract_version": "a2v.installed-packages/1", "observed_at": now(),
        "installation_stage": "environment_packages", "runtime_python": sys.executable,
        "python_packages": {name: {"version": packages[name]} for name in packages},
        "native_npm_root": str(native), "runtime_npm_root": str(runtime / "node_modules"),
        "node_packages": observed, "build_dependency_install": False,
        "scope": "actual_installed_metadata_not_a_resolver_lockfile",
    })
stage("prepare_native_modules", prepare_modules)

gis_artifact_paths = []
def prepare_gis_contract():
    modules = runtime / "node_modules"
    resources = {
        "maplibre_script": modules / "maplibre-gl/dist/maplibre-gl.js",
        "maplibre_css": modules / "maplibre-gl/dist/maplibre-gl.css",
        "maplibre_csp_worker": modules / "maplibre-gl/dist/maplibre-gl-csp-worker.js",
        "cesium_script": modules / "cesium/Build/Cesium/Cesium.js",
        "cesium_widget_css": modules / "cesium/Build/Cesium/Widgets/widgets.css",
        "cesium_workers": modules / "cesium/Build/Cesium/Workers",
        "cesium_assets": modules / "cesium/Build/Cesium/Assets",
    }
    for name, path in resources.items():
        if not path.exists():
            raise FileNotFoundError(f"GIS静态资源缺失：{name} {path}")
        if path.is_file():
            gis_artifact_paths.append(path)
    record = {
        "contract_version": "a2v.gis-runtime/1", "prepared_at": now(),
        "installation_stage": "environment_packages",
        "packages": {name: expected_node[name] for name in
                     ("maplibre-gl", "cesium", "@turf/turf")},
        "node_module_root": str(modules),
        "browser_module_base_url": "/_a2v_modules/",
        "resources": {name: str(path) for name, path in resources.items()},
        "browser_urls": {
            "maplibre_script": "/_a2v_modules/maplibre-gl/dist/maplibre-gl.js",
            "maplibre_css": "/_a2v_modules/maplibre-gl/dist/maplibre-gl.css",
            "maplibre_csp_worker": "/_a2v_modules/maplibre-gl/dist/maplibre-gl-csp-worker.js",
            "cesium_script": "/_a2v_modules/cesium/Build/Cesium/Cesium.js",
            "cesium_widget_css": "/_a2v_modules/cesium/Build/Cesium/Widgets/widgets.css",
            "cesium_base_url": "/_a2v_modules/cesium/Build/Cesium/",
        },
        "cesium_base_url_rule": "在加载Cesium.js前设置window.CESIUM_BASE_URL，Workers/Assets/Widgets从同源目录读取",
        "maplibre_worker_rule": "常规UMD包内置worker；CSP受限页面使用官方独立worker并明确workerUrl",
        "node_resolver_rule": "Node工程从此模块根的package.json创建createRequire，ESM按resolve后的实际路径导入",
        "external_data_rule": "库预装不提供地图瓦片、地形、影像或Ion token；数据源按本任务真实授权选用",
    }
    path = evidence / "gis-runtime.json"
    write(path, record)
    gis_artifact_paths.append(path)
stage("prepare_gis_contract", prepare_gis_contract)

def download_binary(archive, url, expected_sha, expected_bytes, budget):
    start = time.perf_counter()
    received = 0
    first_byte = None
    with requests.get(url, stream=True, timeout=(15, 30)) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError(f"{archive.name}: incomplete response HTTP {response.status_code}")
        with archive.open("wb") as stream:
            for block in response.iter_content(256 * 1024):
                elapsed = time.perf_counter() - start
                if elapsed > budget:
                    raise TimeoutError(f"{archive.name}: received {received} bytes in {elapsed:.1f}s")
                if first_byte is None:
                    first_byte = elapsed
                stream.write(block)
                received += len(block)
        if received != expected_bytes or sha(archive) != expected_sha:
            raise ValueError(f"{archive.name}: size or SHA-256 mismatch ({received} bytes)")
        return {"actual_source": response.url, "http_status": response.status_code,
                "response_headers": {"Content-Length": response.headers.get("Content-Length")},
                "download_seconds": time.perf_counter() - start, "first_byte_seconds": first_byte,
                "bytes": received}


def install_binary(name, urls, expected_sha, expected_bytes, binary, expected_version):
    archive = tools / name
    started = time.perf_counter()
    for index, url in enumerate(urls):
        try:
            transfer = download_binary(archive, url, expected_sha, expected_bytes,
                                       300 if index == 0 else 900)
            break
        except (requests.RequestException, TimeoutError, ValueError) as error:
            print(f"{name}: download from {url} failed: {error}", flush=True)
            archive.unlink(missing_ok=True)
            if index + 1 == len(urls):
                raise
    with tarfile.open(archive) as package:
        package.extractall(tools, filter="data")
    command = [binary, "--version"]
    result = subprocess.run(command, check=True, text=True, capture_output=True)
    if expected_version not in result.stdout.splitlines()[0]:
        raise ValueError(f"{name}真实CLI版本不符")
    archive.unlink()
    row = {"observed_at": now(), "source": url, "sha256": expected_sha,
           "binary": binary, "version": result.stdout.splitlines()[0],
           "command": command, "exit_code": result.returncode,
           "installation_stage": "environment_build_script",
           **transfer, "total_transfer_seconds": time.perf_counter() - started,
           "archive_removed": not archive.exists(), "retained_archive": None}
    write(evidence / ("blender-installation.json" if name.startswith("blender")
                      else "node-installation.json"), row)
    return row

stage("install_node_cli", lambda: install_binary(
    "node-v24.22.3-linux-x64.tar.xz",
    ["https://registry.npmmirror.com/-/binary/node/v24.22.3/node-v24.22.3-linux-x64.tar.xz",
     "https://nodejs.org/dist/v24.22.3/node-v24.22.3-linux-x64.tar.xz"],
    "4f2b175a6d53a5c617a80dba2676238a0688cef28c6da4eba35c7d844e66fcfb",
    32064292, os.environ["A2V_NODE"], "v24.22.3"))
stage("install_blender_cli", lambda: install_binary(
    "blender-4.5.16-linux-x64.tar.xz",
    ["https://mirrors.aliyun.com/blender/release/Blender4.5/blender-4.5.16-linux-x64.tar.xz",
     "https://download.blender.org/release/Blender4.5/blender-4.5.16-linux-x64.tar.xz"],
    "23432b064977908beb1ab4b7f32f024e7331105c875c187dce002aff84b10c11",
    377826288, os.environ["A2V_BLENDER"], "Blender 4.5.16"))

def inspect_blender_cli():
    probe = tools / "blender-runtime-inspect.py"
    probe.write_text('''
import bpy, json, os
from pathlib import Path
from datetime import datetime, timezone
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.view_settings.view_transform = "AgX"
record = {"observed_at":datetime.now(timezone.utc).isoformat(),
 "blender_version":bpy.app.version_string,"version_tuple":list(bpy.app.version),
 "binary":bpy.app.binary_path,"engine":scene.render.engine,
 "cycles_device":scene.cycles.device,"view_transform":scene.view_settings.view_transform,
 "denoiser":scene.cycles.denoiser,
 "scope":"actual_background_CLI_and_bpy_configuration_no_render_or_creative_geometry",
 "render_executed":False,"gpu_claim":"not_claimed"}
Path(os.environ["A2V_BLENDER_CAPABILITIES"]).write_text(json.dumps(record,indent=2)+"\\n")
print(json.dumps(record))
''')
    command = [os.environ["A2V_BLENDER"], "--background", "--factory-startup",
               "--python-exit-code", "1", "--python", str(probe)]
    log_path = evidence / "blender-cli.log"
    with log_path.open("w") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    target = Path(os.environ["A2V_BLENDER_CAPABILITIES"])
    record = json.loads(target.read_text())
    if record["version_tuple"] != [4, 5, 16]:
        raise ValueError("Blender实际bpy版本不符")
    record["execution"] = {"command": command, "exit_code": result.returncode,
                           "combined_log": str(log_path), "log_sha256": sha(log_path),
                           "script": str(probe), "script_sha256": sha(probe)}
    write(target, record)
stage("inspect_blender_cli", inspect_blender_cli)

stage("cache_chromium", lambda: subprocess.run(
    [sys.executable, "-m", "playwright", "install", "chromium"], check=True))

from fontTools.ttLib import TTFont
from playwright.sync_api import sync_playwright
font_rows = []
def prepare_fonts():
    for weight in ("Regular", "Bold"):
        source = Path("/usr/share/fonts/opentype/noto") / f"NotoSansCJK-{weight}.ttc"
        font = TTFont(source, fontNumber=2)
        if font["name"].getDebugName(6) != f"NotoSansCJKsc-{weight}":
            raise ValueError("Noto简体中文字体face不符")
        target = Path(os.environ["A2V_FONT_DIR"]) / f"NotoSansCJKsc-{weight}.otf"
        font.save(target)
        sample = "忙到现在水喝了吗先喝口水再接着忙清爽动起来设计网站"
        if set(sample) - {chr(key) for key in font.getBestCmap()}:
            raise ValueError("预构建中文字体缺字")
        font_rows.append({"path": str(target), "source": str(source), "weight": weight,
                          "sha256": sha(target), "bytes": target.stat().st_size,
                          "sample": sample, "glyph_coverage": "pass"})
        font.close()
stage("prepare_fonts", prepare_fonts)

def inspect_browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            "--no-sandbox", "--enable-webgl", "--use-gl=angle",
            "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        page = browser.new_page()
        page.set_content("<canvas id='c'></canvas>")
        webgl = page.evaluate("""() => {
          const gl=document.getElementById('c').getContext('webgl2');
          if(!gl) throw new Error('WebGL2 unavailable');
          gl.clearColor(.1,.3,.6,1); gl.clear(gl.COLOR_BUFFER_BIT);
          const pixel=new Uint8Array(4);
          gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
          if(pixel[2]<100) throw new Error('WebGL pixel not rendered');
          return {version:gl.getParameter(gl.VERSION),pixel:[...pixel]};
        }""")
        chromium = p.chromium.executable_path
        browser_version = browser.version
        browser.close()
    script = runtime / "inspect-renderers.mjs"
    script.write_text("""
import * as renderer from '@remotion/renderer';
import * as bundler from '@remotion/bundler';
import fs from 'node:fs';
const browser={path:process.argv[3],type:'chromium',chrome_mode:'chrome-for-testing'};
const launched=await renderer.openBrowser('chrome',{
 browserExecutable:browser.path,chromeMode:browser.chrome_mode,logLevel:'error'});
await launched.close({silent:false});
browser.remotion_launch_probe='pass';
const packages=Object.fromEntries(
 Object.keys(JSON.parse(fs.readFileSync(new URL('./package.json',import.meta.url))).dependencies)
 .map(name=>[name,JSON.parse(fs.readFileSync(
 new URL(`./node_modules/${name}/package.json`,import.meta.url))).version]));
fs.writeFileSync(process.argv[2],JSON.stringify({node:process.version,packages,browser,
 renderer_exports:Object.keys(renderer),bundler_exports:Object.keys(bundler)},null,2));
""")
    subprocess.run([os.environ["A2V_NODE"], str(script), str(evidence / "node-renderers.json"),
                    chromium], check=True, cwd=runtime)
    report = {"observed_at": now(), "status": "ready",
              "available_implementations": ["browser_canvas", "three_webgl", "browser_webgl",
                                           "remotion", "manim", "blender_cycles", "rgba_overlay_pillow"],
              "browser_module_mount": {"path": str(runtime / "node_modules"), "base_url": "/_a2v_modules/"},
              "fonts": font_rows, "manim_version": packages["manim"],
              "webgl2": webgl, "chromium_version": browser_version,
              "node": json.loads((evidence / "node-renderers.json").read_text()),
              "scope": "build_time_installed_dependencies_and_browser_checks"}
    write(evidence / "renderer-capabilities.json", report)
    return Path(chromium)
chromium = stage("inspect_browser_and_remotion", inspect_browser)

commands = {}
for name in ("ffmpeg", "ffprobe"):
    binary = shutil.which(name)
    if binary is None:
        raise FileNotFoundError(name)
    result = subprocess.run([binary, "-version"], check=True, text=True, capture_output=True)
    commands[name] = {"path": binary, "version": result.stdout.splitlines()[0]}
reports = {name: str(evidence / name) for name in (
    "blender-installation.json", "blender-capabilities.json", "blender-cli.log",
    "node-renderers.json", "renderer-capabilities.json", "node-installation.json",
    "gis-runtime.json")}
paths = [Path(os.environ["A2V_BLENDER"]), Path(os.environ["A2V_NODE"]), chromium,
         runtime / "installed-packages.json", *map(Path, reports.values()),
          *[Path(row["path"]) for row in font_rows], *gis_artifact_paths]
artifacts = []
for path in paths:
    actual = path.resolve(strict=True)
    if not actual.is_relative_to(root.resolve()):
        raise PermissionError(f"预构建资产超出授权工作根：{path}")
    artifacts.append({"path": str(path), "resolved_path": str(actual),
                      "bytes": actual.stat().st_size, "sha256": sha(actual)})
manifest = {
    "contract_version": "a2v.prebuilt-runtime/1", "build_id": str(uuid.uuid4()),
    "built_at": now(), "status": "ready", "installation_stage": "environment_packages",
    "build_asset_stage": "environment_build_script",
    "build_dependency_install": False, "startup_dependency_install": False,
    "scope": "fixed_runtime_dependencies_CLI_and_browser_checks_no_creative_render",
    "runtime_python": sys.executable, "python_version": sys.version,
    "packages": packages, "node_packages": expected_node, "commands": commands,
    "available_implementations": ["browser_canvas", "three_webgl", "browser_webgl",
                                 "remotion", "manim", "blender_cycles", "rgba_overlay_pillow"],
    "reports": reports, "artifacts": artifacts, "stages": stages,
    "build_script_seconds": time.perf_counter() - started,
    "build_log": str(build / "build.log"), "installation_archives_retained": [],
}
write(build / "build-manifest.json", manifest)
print(json.dumps({"status": "ready", "build_id": manifest["build_id"],
                  "build_script_seconds": manifest["build_script_seconds"]}), flush=True)
A2V_FIXED_RUNTIME
