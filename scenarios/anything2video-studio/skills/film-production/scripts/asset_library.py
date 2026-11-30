#!/usr/bin/env python3
"""Search and materialize free production assets inside a Studio project."""
import argparse
import fcntl
import hashlib
from itertools import islice
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zipfile import ZipFile

LIBRARY = Path(__file__).resolve().parents[1] / "assets/library"
UA = "Anything2Video-Studio/1.0"
PARTICLES = LIBRARY / "particles.zip"
ANIMATION = "https://github.com/WaviestSun/atelier-packs/releases/download/characters-1/UAL1_Standard.glb"
PACKS = {
    "particle": ("Kenney", "https://kenney.nl/assets/particle-pack", PARTICLES,
                 "0d77153a5e7d08e277282bc2912e9e0db0102df74ba267bf5546c7f20c7aea68"),
    "animation": ("Quaternius", "https://quaternius.com/packs/universalanimationlibrary.html", ANIMATION,
                  "69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997"),
}


def remote(url):
    return urlopen(Request(url, headers={"User-Agent": UA}), timeout=60)


def api(url):
    with remote(url) as stream:
        return json.load(stream)


def names(kind):
    filename = "particles.json" if kind == "particle" else "animations.json"
    return json.loads((LIBRARY / filename).read_text())


def match(query, terms):
    words = re.findall(r"[a-z0-9]+", query.lower())
    return all(word in terms.lower() for word in words)


def ambient(**params):
    query = urlencode(dict(type="material", include="title,downloads,thumbnails,maps,url", **params))
    return api("https://ambientcg.com/api/v3/assets?" + query)["assets"]


def materials(row):
    return {f["attributes"]: f for f in row.get("downloads", [])
            if f.get("extension") == "zip" and f.get("url") and f.get("size", 0) > 0}


def search(kind, query, limit):
    if query.strip() and not re.search(r"[a-zA-Z0-9]", query):
        raise ValueError("请将镜头需求转成英文标签后检索")
    if kind in PACKS:
        provider, source, _, _ = PACKS[kind]
        for name in names(kind):
            if match(query, f"{kind} {name} {provider}"):
                yield dict(id=f"{kind}:{name}", provider=provider, source=source,
                           variant="standard", preview=str(LIBRARY / "particles.jpg")
                           if kind == "particle" else source)
        return
    if kind == "material":
        for row in ambient(q=query, limit=limit):
            variants = materials(row)
            if variants:
                yield dict(id="material:" + row["id"], provider="ambientCG", title=row["title"],
                           source=row["url"], preview=row["thumbnails"].get("256-PNG"),
                           maps=row.get("maps"), variants={k: v["size"] for k, v in variants.items()})
        return
    kind_filter = "hdris" if kind == "hdri" else "models"
    rows = api("https://api.polyhaven.com/assets?type=" + kind_filter)
    for key, row in rows.items():
        terms = " ".join([key, row["name"], str(row.get("category", "")), *row.get("tags", [])])
        if match(query, terms):
            group, fmt = ("hdri", "hdr") if kind == "hdri" else ("gltf", "gltf")
            options = api("https://api.polyhaven.com/files/" + key).get(group, {})
            sizes = {}
            for resolution, formats in options.items():
                if fmt in formats:
                    file = formats[fmt]
                    sizes[resolution] = file["size"] + sum(x["size"] for x in file.get("include", {}).values())
            if not sizes:
                continue
            yield dict(id=f"{kind}:{key}", provider="Poly Haven", title=row["name"],
                       source="https://polyhaven.com/a/" + key,
                       preview=row.get("thumbnail_url") or f"https://cdn.polyhaven.com/asset_img/thumbs/{key}.png",
                       variants=sizes, format=fmt)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def cached(cache, spec):
    # Serialize the first download. Verify bytes again before reusing a cache entry.
    key = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    entry = cache / key
    with (cache / (key + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if entry.exists():
            path = entry / "data"
            if digest(path) == (entry / "sha256").read_text():
                return path
            shutil.rmtree(entry)
        with tempfile.TemporaryDirectory(dir=cache) as temp:
            stage = Path(temp) / "entry"
            stage.mkdir()
            path = stage / "data"
            with remote(spec["url"]) as stream, path.open("wb") as out:
                shutil.copyfileobj(stream, out)
            checksum = digest(path)
            if (not path.stat().st_size or spec.get("size", path.stat().st_size) != path.stat().st_size
                    or spec.get("sha256", checksum) != checksum):
                raise ValueError("下载文件大小或 SHA-256 与来源不符")
            if spec.get("md5"):
                with path.open("rb") as stream:
                    if hashlib.file_digest(stream, "md5").hexdigest() != spec["md5"]:
                        raise ValueError("文件与供应方的 MD5 不符")
            (stage / "sha256").write_text(checksum)
            stage.rename(entry)
    return entry / "data"


def inside(directory, relative):
    target = (directory / relative).resolve()
    if not target.is_relative_to(directory.resolve()) or target == directory.resolve():
        raise ValueError("文件路径超出工程目录")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def materialize(kind, name, variant, cache, stage):
    if kind in PACKS:
        provider, source, url, checksum = PACKS[kind]
        if variant != "standard" or name not in names(kind):
            raise ValueError("请选择检索结果中的免费 Standard 资产")
        if kind == "particle":
            if digest(PARTICLES) != checksum:
                raise ValueError("粒子包 SHA-256 不匹配")
            with ZipFile(PARTICLES) as archive:
                (stage / (name + ".png")).write_bytes(archive.read("PNG/" + name + ".png"))
            details = {"sprite": name, "dimensions_px": [512, 512]}
        else:
            path = cached(cache, {"url": url, "sha256": checksum})
            shutil.copyfile(path, stage / "UAL1_Standard.glb")
            details = {"clip": name, "rig": "Universal humanoid", "root_motion": False}
        return provider, source, details
    if kind == "material":
        rows = ambient(id=name, limit=1)
        spec = materials(rows[0]).get(variant) if rows and rows[0]["id"] == name else None
        if not spec:
            raise ValueError("当前公开目录中没有此材质规格")
        with ZipFile(cached(cache, spec)) as archive:
            images = [n for n in archive.namelist() if Path(n).suffix.lower() in {".jpg", ".png", ".exr"}]
            if not images:
                raise ValueError("材质包中没有可用贴图")
            for member in images:
                with archive.open(member) as stream, inside(stage, member).open("xb") as out:
                    shutil.copyfileobj(stream, out)
        return "ambientCG", rows[0]["url"], {"maps": rows[0].get("maps", [])}
    options = api("https://api.polyhaven.com/files/" + name)
    group, fmt = ("hdri", "hdr") if kind == "hdri" else ("gltf", "gltf")
    spec = options.get(group, {}).get(variant, {}).get(fmt)
    if not spec:
        raise ValueError(f"没有此规格，可选分辨率为 {list(options.get(group, {}))}")
    main = Path(urlsplit(spec["url"]).path).name
    for member, item in {main: spec, **spec.get("include", {})}.items():
        shutil.copyfile(cached(cache, item), inside(stage, member))
    details = {"entry": main}
    if kind == "model":
        scene = json.loads((stage / main).read_text())
        details.update(up_axis="+Y", unit="meter", clips=[x.get("name") for x in scene.get("animations", [])])
        bounds = []
        for mesh in scene.get("meshes", []):
            for primitive in mesh["primitives"]:
                pos = scene["accessors"][primitive["attributes"]["POSITION"]]
                bounds.append({"mesh": mesh.get("name"), "min": pos.get("min"), "max": pos.get("max")})
        details["mesh_local_bounds"] = bounds
    return "Poly Haven", "https://polyhaven.com/a/" + name, details


def fetch(project, asset_id, variant):
    if not re.fullmatch(r"(hdri|model|material|animation|particle):[a-zA-Z0-9_-]+", asset_id):
        raise ValueError("使用检索返回的 id")
    kind, name = asset_id.split(":")
    variant = variant or {"material": "1K-JPG", "hdri": "1k", "model": "1k"}.get(kind, "standard")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", variant):
        raise ValueError("无效的规格")
    dest = inside(project, Path("assets/library") / kind / name / variant)
    cache = Path(os.getenv("A2V_ASSET_CACHE", Path(os.getenv("A2V_WORK_DIR", project.parent)) / ".asset-cache"))
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / (hashlib.sha256(str(dest).encode()).hexdigest() + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if dest.exists():
            receipt = json.loads((dest / "receipt.json").read_text())
            for item in receipt["files"]:
                if digest(inside(project, item["path"])) != item["sha256"]:
                    raise ValueError("已下载的工程文件已被修改，请保留修改件并使用新的工程目录")
            return receipt
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            stage = Path(temp) / "bundle"
            stage.mkdir()
            provider, source, details = materialize(kind, name, variant, cache, stage)
            relative = dest.relative_to(project)
            files = [{"path": str(relative / p.relative_to(stage)), "sha256": digest(p),
                      "bytes": p.stat().st_size} for p in sorted(stage.rglob("*")) if p.is_file()]
            receipt = dict(id=asset_id, variant=variant, provider=provider, source=source, price=0,
                           license="CC0-1.0", details=details, files=files, receipt=str(relative / "receipt.json"))
            (stage / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
            stage.rename(dest)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    find = subs.add_parser("search_assets")
    find.add_argument("--kind", choices=["hdri", "model", "material", "particle", "animation"], required=True)
    find.add_argument("--query", default="", help="English tags or clip name")
    find.add_argument("--limit", type=int, choices=range(1, 11), default=5)
    get = subs.add_parser("fetch_asset")
    get.add_argument("--id", required=True)
    get.add_argument("--variant")
    get.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.action == "search_assets":
            result = [dict(item, price=0, license="CC0-1.0")
                      for item in islice(search(args.kind, args.query, args.limit), args.limit)]
        else:
            result = fetch(args.project.resolve(), args.id, args.variant)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"素材库操作失败：{exc}\n")


if __name__ == "__main__":
    main()
