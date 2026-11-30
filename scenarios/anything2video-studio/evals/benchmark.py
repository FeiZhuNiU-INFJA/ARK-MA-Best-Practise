"""Prepare Anything2Video cases and independently measure delivery formats."""
import argparse
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
from zipfile import BadZipFile, ZipFile
from fractions import Fraction
from pathlib import Path, PurePosixPath

EVALS = Path(__file__).resolve().parent
STUDIO = EVALS.parent
TOOLS = {
    "search_assets", "fetch_asset", "inspect", "edit", "code", "chromium", "tts", "audio", "image", "video",
    "seedream_advanced", "seedance_advanced", "seed3d", "threejs", "blender", "identity_review",
}
FORMATS = {"text": {".md", ".txt", ".csv", ".json", ".srt", ".html", ".obj", ".svg"},
           "source": {".png", ".jpg", ".wav", ".mp3", ".mp4", ".pdf", ".obj", ".webm", ".json", ".csv"}}

AXES = {"direction": 20, "picture": 25, "editing": 20, "sound": 20, "accuracy": 15}


def sha256(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cases():
    entries = {}
    for path in sorted((EVALS / "commercial").glob("*.json")):
        group = json.loads(path.read_text(encoding="utf-8"))
        for case in group["cases"]:
            case_id = case["id"]
            if not re.fullmatch(r"pro-[0-9]{2}", case_id) or case_id in entries:
                raise ValueError(f"Invalid or duplicate case ID: {case_id}")
            if not case["title"] or not case["industry"] or not case["input"]["prompt"].strip():
                raise ValueError(f"{case_id}: missing case title, industry or prompt")
            if case.get("suite") not in {"core", "specialty", "combinations", "assets"}:
                raise ValueError(f"{case_id}: missing or unknown suite")
            names = {"prompt.txt", "input.sha256.json"}
            for fixture in case["input"]["assets"]:
                name = fixture["name"]
                kind = fixture["recipe"]["type"]
                if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name):
                    raise ValueError(f"{case_id}: unsafe filename {name}")
                if name in names or Path(name).suffix not in FORMATS[kind] or not fixture["role"]:
                    raise ValueError(f"{case_id}: invalid fixture {name}")
                if kind == "source" and not re.fullmatch(r"[a-f0-9]{64}", fixture["recipe"].get("sha256", "")):
                    raise ValueError(f"{case_id}: missing source digest for {name}")
                names.add(name)
            expected = case["expected"]
            if case["suite"] == "assets" and (not expected.get("asset_kinds")
                    or set(expected["asset_kinds"]) - set(LIBRARY_FORMATS)):
                raise ValueError(f"{case_id}: missing or unknown library asset kinds")
            tools = [*expected["required"], *expected["recommended"], *expected["forbidden"]]
            if set(tools) - TOOLS or len(tools) != len(set(tools)) or not expected["required"]:
                raise ValueError(f"{case_id}: invalid tool contract")
            if len(expected["steps"]) < 3 or len(expected["video_checks"]) < 3:
                raise ValueError(f"{case_id}: missing production steps or video checks")
            output = expected["output"]
            if (output["audio"] not in {"audible", "silent"}
                    or output["delivery"] not in {"mp4", "full"}
                    or output["seconds"] <= 0 or output["fps"] <= 0
                    or min(output["width"], output["height"]) <= 0
                    or not 0 <= output["tolerance"] < output["seconds"]):
                raise ValueError(f"{case_id}: invalid output contract")
            score = expected["commercial_review"]
            if (len(case["input"]["assets"]) < 5 or len(score["gates"]) < 3
                    or set(score["criteria"]) != set(AXES)
                    or not all(score["gates"].values()) or not all(score["criteria"].values())):
                raise ValueError(f"{case_id}: incomplete commercial review")
            case["group"] = group["group"]
            entries[case_id] = case
    if not entries:
        raise ValueError("No cases found")
    return dict(sorted(entries.items()))


def ffmpeg_binary():
    return os.environ.get("FFMPEG_BINARY", "ffmpeg")


def prepare(case, root):
    directory = root / case["id"]
    directory.mkdir(parents=True, exist_ok=True)
    prompt = directory / "prompt.txt"
    prompt.write_text(case["input"]["prompt"] + "\n", encoding="utf-8")
    assets = []
    for fixture in case["input"]["assets"]:
        path = directory / fixture["name"]
        if fixture["recipe"]["type"] == "source":
            source = EVALS / "commercial-media" / case["id"] / path.name
            if not source.is_file():
                raise ValueError(f"Missing commercial input: {source}. See evals/COMMERCIAL.md")
            digest = fixture["recipe"]["sha256"]
            if sha256(source) != digest:
                raise ValueError(f"Commercial input differs from its pinned bytes: {source}")
            if not path.is_file() or sha256(path) != digest:
                shutil.copyfile(source, path)
        else:
            path.write_text(fixture["recipe"]["content"], encoding="utf-8")
        assets.append(path)
    inputs = [prompt, *assets]
    (directory / "input.sha256.json").write_text(
        json.dumps({path.name: sha256(path) for path in inputs}, indent=2) + "\n",
        encoding="utf-8",
    )
    return inputs


def production_command(case, inputs, directory):
    python = STUDIO / ".venv" / "bin" / "python"
    command = [
        str(python if python.is_file() else Path(sys.executable)), str(STUDIO / "scripts" / "produce.py"),
        "--title", case["id"], "--prompt-file", str(inputs[0]), "--output", str(directory),
    ]
    for asset in inputs[1:]:
        command.extend(["--asset", str(asset)])
    if case["expected"]["output"]["delivery"] == "full":
        command.append("--full-delivery")
    return shlex.join(command)


def score_sheet(case, video):
    review = case["expected"].get("commercial_review")
    if review is None:
        raise ValueError("Scoring sheets are only defined for the commercial tier")
    return {
        "case_id": case["id"], "sha256": sha256(video),
        "rubric_sha256": hashlib.sha256(
            json.dumps({"review": review, "weights": AXES}, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "gates": {key: {"criterion": value, "pass": None, "evidence": ""}
                  for key, value in review["gates"].items()},
        "criteria": {key: {"criterion": review["criteria"][key], "weight": weight,
                           "rating": None, "evidence": ""} for key, weight in AXES.items()},
    }


def grade(case, video, sheet):
    template = score_sheet(case, video)
    if any(sheet.get(key) != template[key] for key in ("case_id", "sha256", "rubric_sha256")):
        raise ValueError("Score sheet does not match this case, rubric and final video")
    for key in ("gates", "criteria"):
        if set(sheet[key]) != set(template[key]):
            raise ValueError(f"Incomplete or extra {key} entries")
        for entry in sheet[key].values():
            if not entry["evidence"].strip():
                raise ValueError("Each gate and criterion needs evidence")
    gates = {key: entry["pass"] for key, entry in sheet["gates"].items()}
    ratings = {key: entry["rating"] for key, entry in sheet["criteria"].items()}
    if any(type(value) is not bool for value in gates.values()):
        raise ValueError("Each gate must be true or false")
    if any(type(value) is not int or not 0 <= value <= 4 for value in ratings.values()):
        raise ValueError("Each criterion needs an integer rating from 0 to 4")
    points = sum(AXES[key] * value / 4 for key, value in ratings.items())
    technical = measure(case, video)
    commercial_pass = (technical["format_pass"] and all(gates.values())
                       and points >= 80 and min(ratings.values()) >= 3)
    return {"case_id": case["id"], "sha256": template["sha256"], "format": technical,
            "points": points, "failed_gates": [key for key, passed in gates.items() if not passed],
            "ratings": ratings, "commercial_pass": commercial_pass}


LIBRARY_FORMATS = {"hdri": {".hdr"}, "material": {".jpg", ".png", ".exr"},
                   "model": {".gltf", ".glb"}, "animation": {".glb"}, "particle": {".png"}}


def check_library_bundle(path, required):
    """Verify fetch_asset receipts and their project-relative files inside source.zip."""
    found = set()
    failures = []
    try:
        with ZipFile(path) as bundle:
            for member in bundle.namelist():
                match = re.fullmatch(r"((?:[^/]+/)*)(assets/library/([^/]+)/([^/]+)/([^/]+)/receipt\.json)", member)
                if not match or match[3] not in required:
                    continue
                prefix, relative, kind, name, variant = match.groups()
                receipt = json.loads(bundle.read(member))
                if (receipt["receipt"] != relative or receipt["id"] != f"{kind}:{name}"
                        or receipt["variant"] != variant or type(receipt["price"]) not in (int, float)
                        or receipt["price"] != 0 or not all(receipt.get(k) for k in ("provider", "source", "license"))):
                    raise ValueError(f"invalid free asset receipt: {member}")
                formats = set()
                for item in receipt["files"]:
                    local = PurePosixPath(item["path"])
                    if ".." in local.parts or not local.is_relative_to(PurePosixPath(relative).parent):
                        raise ValueError(f"invalid asset path: {local}")
                    file = bundle.getinfo(prefix + str(local))
                    if not file.file_size or file.file_size != item["bytes"]:
                        raise ValueError(f"asset size mismatch: {file.filename}")
                    digest = hashlib.sha256()
                    with bundle.open(file) as stream:
                        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                            digest.update(chunk)
                    if digest.hexdigest() != item["sha256"]:
                        raise ValueError(f"asset hash mismatch: {file.filename}")
                    formats.add(local.suffix.lower())
                if not (formats & LIBRARY_FORMATS[kind]):
                    raise ValueError(f"missing {kind} file in {member}")
                found.add(kind)
    except (OSError, BadZipFile, KeyError, TypeError, ValueError, RuntimeError) as error:
        failures.append(f"asset library: {error}")
    missing = set(required) - found
    if missing:
        failures.append("missing verified asset kinds: " + ", ".join(sorted(missing)))
    return failures


def measure(case, video):
    expected = case["expected"]["output"]
    ffprobe = os.environ.get("FFPROBE_BINARY", "ffprobe")
    probe_run = subprocess.run(
        [ffprobe, "-v", "error", "-count_frames", "-show_streams", "-show_format",
         "-of", "json", str(video)],
        capture_output=True, text=True,
    )
    digest = sha256(video)
    if probe_run.returncode:
        return {"case_id": case["id"], "sha256": digest, "format_pass": False,
                "measurements": {}, "failures": [f"probe failed: {probe_run.stderr.strip()}"]}
    probe = json.loads(probe_run.stdout)
    streams = probe["streams"]
    pictures = [stream for stream in streams if stream["codec_type"] == "video"]
    sounds = [stream for stream in streams if stream["codec_type"] == "audio"]
    failures = []
    if video.name != "final.mp4":
        failures.append("expected final.mp4")
    if "mp4" not in probe["format"]["format_name"].split(","):
        failures.append("expected an MP4-compatible container")
    if len(pictures) != 1:
        failures.append(f"expected one video track, found {len(pictures)}")
    measurements = {"audio_tracks": len(sounds)}
    if pictures:
        picture = pictures[0]
        fps = Fraction(picture["avg_frame_rate"])
        frame_count = picture.get("nb_read_frames", "0")
        frames = int(frame_count) if frame_count.isdecimal() else 0
        frame_duration = float(frames / fps) if fps else 0
        duration = float(picture.get("duration", frame_duration))
        measurements.update(width=picture["width"], height=picture["height"],
                            fps=str(fps), frames=frames, seconds=duration,
                            codec=picture["codec_name"], pixel_format=picture.get("pix_fmt"))
        for field in ("width", "height", "fps"):
            actual = fps if field == "fps" else measurements[field]
            if actual != expected[field]:
                failures.append(f"{field}: {actual}, expected {expected[field]}")
        if any(abs(value - expected["seconds"]) > expected["tolerance"] + 1e-6
               for value in (duration, frame_duration)):
            failures.append(f"duration: {duration:.3f}s ({frame_duration:.3f}s by frame count), "
                            f"expected {expected['seconds']} ± {expected['tolerance']}s")
        if picture["codec_name"] != "h264" or picture.get("pix_fmt") != "yuv420p":
            failures.append("expected H.264 / yuv420p")
    if pictures:
        mapping = ["-map", "0:v"]
        if sounds:
            mapping.extend(["-map", "0:a"])
        decode = subprocess.run(
            [ffmpeg_binary(), "-hide_banner", "-v", "error", "-nostdin", "-xerror", "-i",
             str(video), *mapping, "-f", "null", "-"],
            capture_output=True, text=True,
        )
        if decode.returncode or decode.stderr.strip():
            failures.append(f"decode failed: {decode.stderr.strip()}")
    peak_levels = []
    for index, sound in enumerate(sounds):
        if sound["codec_name"] != "aac":
            failures.append(f"audio track {index + 1} must use AAC")
        audio = subprocess.run(
            [ffmpeg_binary(), "-hide_banner", "-nostdin", "-i", str(video),
             "-map", f"0:a:{index}", "-af", "volumedetect", "-f", "null", "-"],
            check=True, capture_output=True, text=True,
        )
        match = re.search(r"max_volume:\s*(-?(?:inf|[0-9.]+)) dB", audio.stderr)
        if match is None:
            failures.append(f"audio track {index + 1} has no peak measurement")
        else:
            peak_levels.append(float(match[1]))
    measurements["audio_peak_dbfs"] = [level if math.isfinite(level) else str(level) for level in peak_levels]
    audio_ok = (any(level > -60 for level in peak_levels) if expected["audio"] == "audible"
                else all(level <= -90 for level in peak_levels))
    if not audio_ok:
        failures.append(f"expected audio policy {expected['audio']}")
    if expected["delivery"] == "full":
        required = ("storyboard.png", "contact-sheet.jpg", "manifest.json",
                    "verification.json", "quality-review.json", "source.zip", "delivery.json")
        for name in required:
            path = video.parent / name
            if not path.is_file() or not path.stat().st_size:
                failures.append(f"missing full delivery artifact: {name}")
    if case["expected"].get("asset_kinds"):
        failures.extend(check_library_bundle(video.parent / "source.zip", case["expected"]["asset_kinds"]))
    return {"case_id": case["id"], "sha256": digest, "format_pass": not failures,
            "measurements": measurements, "failures": failures}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, default=EVALS / ".work")
    sub = parser.add_subparsers(dest="action", required=True)
    for action, help_text in (("list", "list cases"), ("prepare-all", "prepare case inputs")):
        command = sub.add_parser(action, help=help_text)
        command.add_argument("--suite", choices=("standard", "core", "specialty", "combinations", "assets", "all"), default="standard",
                             help="select cases (default: standard = core + combinations)")
    for action in ("show", "prepare", "command", "check", "score-sheet", "grade"):
        command = sub.add_parser(action)
        command.add_argument("case_id")
        if action in {"check", "score-sheet", "grade"}:
            command.add_argument("video", type=Path)
        if action == "grade":
            command.add_argument("sheet", type=Path)
    args = parser.parse_args()
    entries = cases()
    if args.action in {"list", "prepare-all"} and args.suite != "all":
        selected = {"core", "combinations"} if args.suite == "standard" else {args.suite}
        entries = {key: case for key, case in entries.items() if case["suite"] in selected}
    if args.action == "list":
        for case in entries.values():
            print(f"{case['id']}\t{case['group']}\t{case['industry']}\t{case['title']}")
        return 0
    root = args.work_dir.resolve()
    if args.action == "prepare-all":
        for case in entries.values():
            prepare(case, root / "inputs")
            print(case["id"])
        return 0
    case = entries.get(args.case_id)
    if case is None:
        parser.error(f"unknown case: {args.case_id}")
    if args.action == "show":
        print(json.dumps(case, ensure_ascii=False, indent=2))
    elif args.action == "check":
        result = measure(case, args.video)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["format_pass"] else 1
    elif args.action == "score-sheet":
        print(json.dumps(score_sheet(case, args.video), ensure_ascii=False, indent=2))
    elif args.action == "grade":
        result = grade(case, args.video, json.loads(args.sheet.read_text(encoding="utf-8")))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["commercial_pass"] else 1
    else:
        inputs = prepare(case, root / "inputs")
        if args.action == "prepare":
            print(inputs[0].parent)
        else:
            print(production_command(case, inputs, root / "results" / case["id"]))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
