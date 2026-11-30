set -eu
mkdir -p "$A2V_WORK_DIR" "$A2V_OUTPUT_DIR/source/evidence/environment"
exec > "$A2V_OUTPUT_DIR/source/evidence/environment/setup.log" 2>&1
python3 -m venv "$A2V_WORK_DIR/runtime-venv"
export PATH="$(dirname "$A2V_PYTHON"):$PATH"
"$A2V_PYTHON" -m pip install --index-url https://mirrors.volces.com/pypi/simple Pillow==11.3.0 numpy==2.2.6 websockets==15.0.1 jsonschema==4.25.1 playwright==1.55.0 fonttools==4.59.2 requests==2.32.5
"$A2V_PYTHON" -m playwright install --with-deps chromium
"$A2V_PYTHON" <<'A2V_BROWSER_PROBE'
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
    page=browser.new_page()
    page.set_content("<canvas width='32' height='32'></canvas>")
    page.evaluate("document.querySelector('canvas').getContext('2d').fillRect(0,0,32,32)")
    browser.close()
A2V_BROWSER_PROBE
