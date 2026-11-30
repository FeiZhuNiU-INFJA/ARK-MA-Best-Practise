#!/usr/bin/env python3
"""Generate consistent concept-product input references with Seedream via Ark."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request

import _bootstrap
from ma import Client, save

MODEL = "doubao-seedream-5-5-261028"
IDENTITY = (
    "One original fictional unbranded compact semi-automatic espresso machine. "
    "A rounded rectangular sage-green satin metal housing; a brushed stainless-steel front panel; "
    "exactly ONE circular white analogue gauge with a thin champagne-brass rim, centered on the upper front; "
    "exactly TWO small black round push buttons horizontally aligned on the upper left of the front panel; "
    "one chrome brew group centered below the gauge; a dark walnut portafilter handle extending forward; "
    "one polished chrome steam wand attached on the machine's RIGHT side with a small dark walnut side knob; "
    "one rectangular steel drip tray with black horizontal grating; black low base. "
    "No touchscreen, no extra gauge, no milk hose, no logos, no brand, no lettering, no numerals. "
    "A physically plausible premium countertop appliance, restrained industrial design and realistic metal/wood materials. "
)


def generate(directory, basename, prompt, reference=None):
    client = Client()
    target = directory/basename
    metadata = target.with_suffix(".generation.json")
    signature = hashlib.sha256((MODEL+prompt+(hashlib.sha256(reference.read_bytes()).hexdigest() if reference else "")).encode()).hexdigest()
    if target.exists() and metadata.exists():
        existing = json.loads(metadata.read_text())
        if existing.get("signature") == signature and existing.get("sha256") == hashlib.sha256(target.read_bytes()).hexdigest():
            print("Reuse", basename, flush=True)
            return existing
    if metadata.exists() and json.loads(metadata.read_text()).get("status") == "submission_unknown":
        raise RuntimeError("Previous image submission outcome unknown; reconcile instead of blindly resubmitting: "+basename)
    record = {"model": MODEL, "signature": signature, "prompt": prompt, "reference_basename": reference.name if reference else None,
              "status": "submitting"}
    save(metadata, record)
    payload = {"model": MODEL, "prompt": prompt, "size": "2048x2048", "watermark": False, "response_format": "b64_json"}
    if reference:
        payload["image"] = "data:image/png;base64,"+base64.b64encode(reference.read_bytes()).decode()
    try:
        response = client.request("POST", "/images/generations", payload, timeout=180)
    except Exception:
        record["status"] = "submission_unknown"
        save(metadata, record)
        raise
    items = response.get("data", [])
    if not items:
        record.update(status="failed", response=client.clean(response));save(metadata, record)
        raise RuntimeError("Image provider returned no image")
    item = items[0]
    if item.get("b64_json"):
        data = base64.b64decode(item["b64_json"])
    else:
        url = item.get("url", "")
        if urllib.parse.urlparse(url).scheme != "https":
            raise ValueError("Image provider needs base64 data or HTTPS output")
        with urllib.request.urlopen(url, timeout=120) as download:
            data = download.read()
    from PIL import Image
    import io
    with Image.open(io.BytesIO(data)) as image:
        image.load(); image.convert("RGB").save(target)
        dimensions = list(image.size)
    record.update(status="complete", basename=basename, sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                  dimensions=dimensions, returned_model=response.get("model"), usage=response.get("usage"),
                  response_id=response.get("id"))
    save(metadata, record)
    print("Generated", basename, dimensions, flush=True)
    return record


def pack(directory):
    directory.mkdir(parents=True, exist_ok=True)
    master = directory/"product-master.png"
    primary = generate(directory, master.name, IDENTITY+
        "Clean studio product photography, front-right three-quarter view, entire machine visible, "
        "centered at useful scale on a light warm-grey seamless background. Soft neutral white key light, "
        "clear component layout, precise materials, no cups, no people, no surrounding appliances. "
        "This is the authoritative product identity reference, not a mood poster.")
    jobs = [
        ("product-front.png", "Show the SAME exact machine from a nearly straight-on front view. Keep the original component topology, proportions and material colours. "
         "The gauge remains upper-center, two black buttons upper-left, brew group lower-center, steam wand on the machine's right, same walnut handles and drip tray. "
         "Do not add, remove or redesign parts. Same light warm-grey studio background. Full product visible."),
        ("product-right.png", "Show the SAME exact machine from a slightly more right-sided front three-quarter angle, about 55 degrees, still showing its front panel clearly. "
         "Keep the same housing, centered gauge, two upper-left buttons, brew group, walnut handle, steam wand with right-side walnut knob, and rectangular drip tray. "
         "The perspective changes but the appliance design does not. No additional controls. Same neutral studio lighting and warm-grey seamless background.")]
    with ThreadPoolExecutor(max_workers=2) as executor:
        extras = list(executor.map(lambda item: generate(directory, item[0], IDENTITY+item[1], master), jobs))
    save(directory/"reference-pack.json", {"purpose": "Externally generated product images supplied as MA inputs; fictional concept appliance", "master": primary, "references": extras})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    pack(parser.parse_args().output.resolve())
