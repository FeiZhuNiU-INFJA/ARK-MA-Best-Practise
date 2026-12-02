"""Build offline reading indexes from the research snapshots. Never run upstream code."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "source-study"
LIBRARY = HERE.parents[1] / "skills/film-production/references/library"


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, columns, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def working_files(root):
    for parent, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            yield (Path(parent) / name).relative_to(root).as_posix()


def safe_file(root, path):
    file = root / path
    return file if file.resolve().is_relative_to(root.resolve()) and file.is_file() else None


def tree(root, rev):
    marker = root / ".git/source-archive.json"
    if marker.exists():
        assert json.loads(marker.read_text())["commit"] == rev
        return list(working_files(root))
    result = subprocess.run(["git", "-C", str(root), "ls-tree", "-rz", "--name-only", rev],
                            capture_output=True, check=True)
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != rev:
        raise ValueError(f"Check out {rev} before building from {root}")
    return result.stdout.decode().rstrip("\0").split("\0") if result.stdout else []


# Some hosts load named Markdown procedures rather than SKILL.md directories.
# Include authored entries, keeping catalogue cards and crosslinks separate.
NAMED_PROCEDURES = {
    "ArtCog/chatcut": ["skills/" + name + ".md" for name in
                       ("montage", "hook-editing", "cutting", "subtitles", "motion", "sound", "production-rules")],
    "remotion-dev/remotion": ["packages/template-prompt-to-motion-graphics/src/skills/" + name + ".md"
                              for name in ("charts", "typography", "sequencing", "transitions", "spring-physics",
                                           "social-media", "3d", "messaging")],
    "VisualxIntelligence/motion-tools-and-skills": ["skills/img2threejs/skills/generic-extract-skill.md"],
    "promptwhisper/media2threejs": ["skills/generic-extract-skill.md"],
    "diffusionstudio/editor": ["docs/skills/editor.md", "docs/skills/watch.md"],
    "neopen/video-clip-agent": [".claude/skills/" + name + ".md" for name in
                               ("validation", "project", "project-conventions", "agent-development", "code-standards")],
}


def metadata(content, path):
    text = content.decode("utf-8-sig", errors="replace")
    match = re.search(r"^name:[ \t]*(.+)$", text[:5000], re.M) if text.startswith("---") else None
    title = re.search(r"^# (.+)$", text, re.M)
    fallback = Path(path).parent.name if Path(path).name.lower() == "skill.md" else Path(path).stem
    name = match.group(1).strip().strip("\"'") if match else title.group(1).strip() if title else fallback
    headings = [h.strip() for h in re.findall(r"^## ([^\n]+)", text, re.M)
                if h.strip().lower() not in ("overview", "usage", "purpose", "introduction", "when to use", "安装")]
    return name[:140], " · ".join(headings[:5])[:240]


# Hints come from the authored name and first-level sections, with implementation
# and repository maintenance kept out of the default production routes.
STAGES = [
    ("声音", "audio sound music vocal voice speech dub foley lyric podcast 听感 旁白 配音 配乐 拟音 声音 音乐"),
    ("剪辑", "edit montage pacing trimming cut- subtitle caption transcript roughcut multicam 剪辑 剪口 粗剪 字幕 蒙太奇"),
    ("导演", "story director scriptwriting screenplay screenwriting narrative blocking storyboard drama 演出 导演 剧本 分镜 剧情"),
    ("美术", "taste art-direction aesthetic lookbook lookdev light- lighting color- colour moodboard palette material texture brand- visual-design 美术 灯光 色调 品牌 材质 配色"),
    ("动态设计", "motion animat typography kinetic infographic chart transition lottie gsap remotion shader webgl spring- lettering 排版 图表 动效 动画"),
    ("摄影与空间", "camera cinematic lens framing composition shot- shotcraft blender threejs previs 3d- cinematograph render-camera set-dressing 摄影 运镜 空间 镜头 三维"),
    ("生成与连续性", "seedance i2v t2v text-to-video image-to-video continuity consistent character asset-bible keyframe b-roll higgsfield sora- 角色 生成 关键帧 连续性"),
    ("取材与证据", "asset- ingest capture footage reference- screen-record clip-select data-visual 素材 引用 采集 录屏"),
    ("验收与交付", "render export ffmpeg delivery loudness quality-gate qa-video mux 审片 导出 渲染 交付"),
]


def classify(repo, path, name, headings):
    parts = Path(path).parts
    label = parts[-2] if len(parts) > 1 and parts[-1].lower() == "skill.md" else Path(path).stem
    label = (name + " " + label).lower().replace("_", "-")
    context = headings.lower()
    if any(term in label for term in ("automation", "pull-request", "code-review", "codebase", "deploy",
           "debugging", "backend-pattern", "github-action", "api-design", "unit-test", "security",
           "refactor", "onboard-dev", "dependency", "benchmark-kernel", "git-workflow")):
        return "工程与运营"
    for text in (label, context):
        matches = [(sum(term in text for term in terms.split()), stage) for stage,terms in STAGES]
        score, stage = max(matches, key=lambda match: match[0])
        if score:
            return stage
    if repo.split("/")[0] == "ComposioHQ" or repo in ("affaan-m/ECC", "nexu-io/html-anything"):
        return "工程与运营"
    return "按题查证"


def build(sources, extras, output):
    output.mkdir(parents=True, exist_ok=True)
    historical = {(r["repository"], r["path"]): r for r in rows(STUDY / "historic-files.csv")}
    versions = rows(STUDY / "snapshots.csv")
    versions += [dict(row, status="additional") for row in rows(HERE / "extra-versions.csv")]
    packs = json.loads((HERE / "reading-packs.json").read_text())
    manifests = {}
    coverage = []
    documents = {}
    legacy = rows(HERE.parent / "awesome-video-skills/skill-files.csv")
    aliases = {"calesthio/OpenMontage": "OpenMontageInc/OpenMontage"}
    previous = {r["repository"]: r for r in rows(STUDY / "source-locators.csv")}
    for record in versions:
        repo, rev, status = record["repository"], record["commit"], record["status"]
        root = (extras if status == "additional" else sources) / repo
        if status == "failed":
            root = sources / ".history" / repo
            files = [p for (r, p), v in historical.items() if r == repo and v["status"] == "verified"]
            status = "historical-partial" if any(v["status"] != "verified" for (r,_),v in historical.items() if r==repo) else "historical"
            if not files:
                status = "successor-only" if repo == "animspark/animspark" else "unavailable"
        else:
            # An optional listing accompanies text-only materializations; it is a list of
            # paths from the same pinned Git tree. Full clones work without this file.
            listing = root.parent / (root.name + ".paths")
            if status == "additional" and listing.exists():
                files = listing.read_text().splitlines()
            else:
                files = tree(root, rev)
        paths = sorted(p for p in files if p.rsplit("/", 1)[-1].casefold() == "skill.md"
                       or p in NAMED_PROCEDURES.get(repo, ()))
        include = packs.get(repo, {})
        if include.get("commit") != rev:
            include = {}
        pack_count = 0
        for path in files:
            if not include or not any(fnmatchcase(path, pattern) for pattern in include["files"]):
                continue
            file = safe_file(root, path)
            if not file:
                raise ValueError(f"Reading pack source missing: {repo} {path}")
            documents[f"{repo}/{path}"] = file.read_bytes()
        for path in paths:
            file = safe_file(root, path)
            if not file:
                raise ValueError(f"Missing original: {repo}/{path}")
            content = file.read_bytes()
            digest = sha256(content).hexdigest()
            name, headings = metadata(content, path)
            url = f"https://github.com/{repo}/blob/{rev}/{quote(path)}" if rev else historical[(repo,path)]["source"]
            if not rev and digest != historical[(repo,path)]["sha256"]:
                raise ValueError(f"Historical source mismatch: {repo}/{path}")
            local = f"{repo}/{path}"
            bundled = local in documents and bool(include)
            if bundled:
                pack_count += 1
            manifests[repo,rev,path] = dict(repository=repo, commit=rev, path=path, topic=classify(repo,path,name,headings),
                kind="manifest" if Path(path).name.lower() == "skill.md" else "named", name=name, headings=headings,
                sha256=digest, reading="offline" if bundled else "source", source=url)
        prior = previous.get(repo, {})
        coverage.append(dict(repository=repo, commit=rev, evidence=status, entries=len(paths), offline=pack_count,
                             prior_practice=prior.get("production_practice",""), prior_source=record.get("source") or prior.get("reviewed_source","")))
    # Cross-check older path-only records; retain entries omitted by archival materialization.
    for row in legacy:
        repo = aliases.get(row["repository"],row["repository"])
        path = row["manifest_path"]
        rev = row["source_url"].split("/blob/")[1].split("/")[0]
        if (repo,rev,path) not in manifests:
            if repo == "elithril/blender-kiln" and path == "SKILL.md":
                # The root Git symlink resolves to the manifest inside plugin/.
                target = manifests[repo, rev, "plugin/SKILL.md"]
                manifests[repo, rev, path] = dict(target, path=path, kind="alias")
            else:
                raise ValueError(f"Unresolved historical manifest: {repo}/{path}")
    counts = Counter((r,v) for r,v,p in manifests)
    for row in coverage:
        row["entries"] = counts[row["repository"],row["commit"]]
    columns = ["repository","commit","path","topic","kind","name","headings","sha256","reading","source"]
    records = [manifests[key] for key in sorted(manifests)]
    write_csv(HERE / "skills.csv", columns, records)
    write_csv(output / "skills.csv", columns, [row for row in records if row["reading"] == "offline"])
    write_csv(HERE / "repositories.csv", ["repository","commit","evidence","entries","offline","prior_practice","prior_source"],
              sorted(coverage,key=lambda r:(r["repository"].lower(),r["commit"])))
    with ZipFile(output / "originals.zip", "w") as archive:
        for name, content in sorted(documents.items()):
            info = ZipInfo(name, date_time=(1980,1,1,0,0,0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, content)
    print(len(coverage), "repository versions;", len(manifests), "manifests;", len(documents), "offline files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=STUDY / "sources")
    parser.add_argument("--extras", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=LIBRARY)
    args = parser.parse_args()
    build(args.sources, args.extras, args.output)
