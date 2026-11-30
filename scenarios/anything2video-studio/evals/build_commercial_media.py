"""Build commercial inputs from local reference sheets and the prior espresso project."""
import argparse
import math
import random
import shutil
import sys
import wave
from array import array
from pathlib import Path
from zipfile import ZipFile

from PIL import Image


EVALS = Path(__file__).resolve().parent
MEDIA = EVALS / "commercial-media"
SHEETS = {
    "pro-01": ("front.png", "three-quarter.png", "detail.png"),
    "pro-02": ("side.png", "heel.png", "material.png"),
    "pro-04": ("aisle.png", "dispatch.png", "probe.png"),
    "pro-05": ("loom.png", "thread.png", "hall.png"),
    "pro-06": ("exterior.png", "tray.png", "ticket.png"),
    "pro-07": ("slipway.png", "rope.png", "window.png"),
    "pro-12": ("jar-front.png", "jar-open.png", "tabletop.png"),
    "pro-13": ("entry.png", "gallery-a.png", "gallery-b.png"),
    "pro-14": ("pose-low.png", "pose-turn.png", "pose-end.png"),
    "pro-18": ("harbor.png", "courier.png", "lighthouse.png"),
    "pro-19": ("lamp-off.png", "lamp-on.png", "glaze.png"),
}
SHEET_TRIM = {"pro-18": 30}
CLIPS = {
    "A-hero.mp4": "shot-1.mp4",
    "B-pour.mp4": "shot-3.mp4",
    "C-steam-risk.mp4": "shot-4.mp4",
    "D-cup.mp4": "shot-5.mp4",
    "E-end.mp4": "shot-6.mp4",
    "F-button-a.mp4": "shot-2.mp4",
    "G-button-b.mp4": "shot-2-retry.mp4",
    "music.wav": "music.wav",
}


def split_reference_sheets():
    for case_id, filenames in SHEETS.items():
        target = MEDIA / case_id
        target.mkdir(exist_ok=True)
        with Image.open(MEDIA / "reference-sheets" / f"{case_id}.png") as sheet:
            column, remainder = divmod(sheet.width, len(filenames))
            if remainder or column < 300:
                raise ValueError(f"Invalid reference sheet for {case_id}: {sheet.size}")
            margin = SHEET_TRIM.get(case_id, 0)
            for index, name in enumerate(filenames):
                sheet.crop((index * column + margin, margin,
                            (index + 1) * column - margin, sheet.height - margin)).save(target / name)


def make_tidal_bed():
    rate = 24000
    duration = 70
    randomizer = random.Random(4231)
    wind = tide = 0.0
    samples = array("h")
    for sample in range(rate * duration):
        time = sample / rate
        noise = randomizer.uniform(-1, 1)
        tide += 0.018 * (noise - tide)
        wind += 0.004 * (noise - wind)
        surf_wells = 0.3 + 0.7 * math.sin(time * math.pi / 5.7) ** 2
        taper = min(1, time / 1.8, (duration - time) / 2.5)
        distance_gain = max(0.25, 1.0 - (time - 27) / 65)
        water = 0.42 * surf_wells * tide * distance_gain
        gust = 0.8 * wind * (0.57 + 0.3 * math.sin(time / 2.9))
        ripple = 0.013 * noise * surf_wells
        mid = int((water + gust + ripple) * taper * 32767)
        offset = int((tide - wind) * taper * 400)
        samples.extend((mid + offset, mid - offset))
    if sys.byteorder == "big":
        samples.byteswap()
    with wave.open(str(MEDIA / "pro-07" / "tidal-bed.wav"), "wb") as stream:
        stream.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


def write_obj(path, components):
    rows = ["# Fixture units: millimetres. Shared assembly coordinates."]
    faces = ((1, 4, 3, 2), (5, 6, 7, 8), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 4, 8, 7), (4, 1, 5, 8))
    for index, (name, low, high) in enumerate(components):
        x1, y1, z1 = low
        x2, y2, z2 = high
        rows.append(f"o {name}")
        for z in (z1, z2):
            rows.extend(f"v {x} {y} {z}" for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)))
        rows.extend("f " + " ".join(str(vertex + 8 * index) for vertex in face) for face in faces)
    path.write_text("\n".join(rows) + "\n", encoding="ascii")


def make_geometry():
    target = MEDIA / "pro-09"
    target.mkdir(exist_ok=True)
    write_obj(target / "base.obj", [
        ("floor", (-60, -40, 0), (60, 40, 3)),
        ("left_wall", (-60, -40, 3), (-56, 40, 14)),
        ("right_wall", (56, -40, 3), (60, 40, 14)),
        ("back_wall", (-56, 36, 3), (56, 40, 14)),
        ("rail_left", (-46, -39, 3), (-41.5, 35, 8)),
        ("rail_right", (41.5, -39, 3), (46, 35, 8)),
    ])
    write_obj(target / "tray.obj", [
        ("carrier", (-41, -34, 3.3), (41, 33, 7.2)),
        ("front_tab", (-15, -39, 4), (15, -34, 9.2)),
    ])
    write_obj(target / "cover.obj", [("lid", (-60, -40, 15), (60, 40, 18))])


def extract_clips(source):
    target = MEDIA / "pro-10"
    target.mkdir(exist_ok=True)
    with ZipFile(source) as archive:
        for local, member in CLIPS.items():
            with archive.open(f"assets/{member}") as fixture, (target / local).open("wb") as output:
                shutil.copyfileobj(fixture, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--espresso-source", type=Path, default=EVALS.parent /
                        "outputs/complex-espresso/delivery/source.zip")
    args = parser.parse_args()
    split_reference_sheets()
    make_tidal_bed()
    make_geometry()
    extract_clips(args.espresso_source)


if __name__ == "__main__":
    main()
