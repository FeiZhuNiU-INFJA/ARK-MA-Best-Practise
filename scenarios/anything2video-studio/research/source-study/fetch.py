"""Materialize pinned source trees. Run with Python 3 and Git 2.39+."""
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import shutil
import tarfile
import tempfile
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCES = HERE / "sources"
LOCK = HERE / "snapshots.csv"
# Exclude media and weight formats. Source, tests, docs, workflows and configs
# (including files without extensions) remain in the working tree.
MEDIA = "mp4 mov mkv avi webm m4v png jpg jpeg gif webp exr tif tiff wav flac mp3 ogg safetensors ckpt onnx pth pt gguf bin blend glb fbx zip tar gz 7z pdf".split()


EXTRA_EXCLUDES = {
    'notofonts/noto-cjk': ['*.ttf', '*.otf', '*.ttc', '*.woff2'],
    'YaoFANGUK/video-subtitle-generator': ['infer_model_*', 'ffmpeg', '*.exe', '*.flv'],
    'YaoFANGUK/video-subtitle-remover': ['*.pdiparams', 'ffmpeg', '*.exe'],
}


def excluded_formats(repo):
    # This pinned tree consists of a single image. Preserve its only artifact.
    return [] if repo == 'shaozheng0503/aimv-studio' else MEDIA


def read_rows(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def inventory():
    repos = re.findall(r'https://github.com/([\w.-]+/[\w.-]+)', (ROOT / 'repositories.md').read_text())
    repos.append('Khaledik/cinematic-film')
    pins = {}
    for filename in ['source-index.json', 'followup/source-index.json']:
        for row in json.loads((ROOT / filename).read_text())['repositories']:
            pins[row['url'].split('github.com/')[-1].lower()] = row['commit']
    for row in read_rows(ROOT / 'awesome-video-skills/inventory.csv'):
        if row['observed_commit']:
            pins[row['repository_url'].split('github.com/')[-1].lower()] = row['observed_commit']
    for row in read_rows(ROOT / 'awesome-video-skills/repository-review.csv'):
        match = re.search(r'github.com/([^/]+/[^/]+)/blob/([a-f0-9]{40})/', row['source_url'])
        if match:
            pins[match[1].lower()] = match[2]
    if LOCK.exists():
        pins.update({r['repository'].lower(): r['commit'] for r in read_rows(LOCK) if r['commit']})
    return [(repo, pins.get(repo.lower(), 'HEAD')) for repo in dict.fromkeys(repos)]


def archive(repo, ref, target):
    """Fallback for proxies which serve archives but reject Git fetch."""
    marker = target / '.git/source-archive.json'
    if marker.exists():
        previous = json.loads(marker.read_text())
        if ref in ('HEAD', previous['commit']):
            return repo, previous['commit'], 'archive', previous['files'], ''
    url = f'https://codeload.github.com/{repo}/tar.gz/{ref}'
    with tempfile.TemporaryDirectory(dir=SOURCES) as work:
        stage = Path(work)
        count = 0
        with urllib.request.urlopen(url, timeout=90) as stream, tarfile.open(fileobj=stream, mode='r|gz') as tar:
            for entry in tar:
                commit = tar.pax_headers.get('comment', '')
                if not re.fullmatch(r'[0-9a-f]{40}', commit) or ref not in (commit, 'HEAD'):
                    raise ValueError('archive commit mismatch')
                parts = Path(entry.name).parts[1:]
                if not parts or any(x in ('.git', '..', '/') for x in parts):
                    continue
                path = stage.joinpath(*parts)
                if not entry.isfile() or path.suffix[1:] in excluded_formats(repo) or any(
                    path.match(pattern) for pattern in EXTRA_EXCLUDES.get(repo, [])
                ):
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as src, path.open('wb') as dest:
                    shutil.copyfileobj(src, dest)
                path.chmod(0o755 if entry.mode & 0o111 else 0o644)
                count += 1
        if not count:
            raise ValueError('empty archive')
        for path in stage.iterdir():
            if (target / path.name).exists() or (target / path.name).is_symlink():
                raise ValueError('existing working files; refusing archive overlay')
        for path in stage.iterdir():
            path.rename(target / path.name)
        marker.write_text(json.dumps({'commit': commit, 'files': count}))
    return repo, commit, 'archive', count, ''


def fetch(item):
    repo, ref = item
    target = SOURCES / repo
    target.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GIT_LFS_SKIP_SMUDGE='1')

    def git(*args):
        result = subprocess.run(['git', '-C', str(target), *args], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=450)
        if result.returncode:
            raise ValueError((result.stderr.strip() or 'Git command failed').splitlines()[-1][:250])
        return result.stdout.strip()

    try:
        if not (target / '.git').exists():
            git('init', '-q')
        if (target / '.git/source-archive.json').exists():
            return archive(repo, ref, target)
        url = 'https://github.com/' + repo + '.git'
        git('config', 'remote.origin.url', url)
        git('config', 'remote.origin.promisor', 'true')
        git('config', 'remote.origin.partialclonefilter', 'blob:none')
        git('config', 'core.sparseCheckout', 'true')
        patterns = ['*.' + ext for ext in excluded_formats(repo)] + EXTRA_EXCLUDES.get(repo, [])
        (target / '.git/info/sparse-checkout').write_text('/*\n' + ''.join('!' + p + '\n' for p in patterns))
        try:
            head = git('rev-parse', '--verify', 'HEAD')
        except ValueError:
            head = ''
        if head != ref:
            git('fetch', '-q', '--no-tags', '--filter=blob:none', '--depth=1', 'origin', ref)
            git('checkout', '-q', '--detach', 'FETCH_HEAD')
        head = git('rev-parse', 'HEAD')
        files = git('ls-files', '-t', '-z').split('\0')
        count = sum(entry.startswith('H ') for entry in files)
        return repo, head, 'downloaded', count, ''
    except (ValueError, subprocess.TimeoutExpired) as error:
        try:
            return archive(repo, ref, target)
        except (OSError, ValueError, tarfile.TarError, EOFError) as archive_error:
            return repo, ref if ref != 'HEAD' else '', 'failed', 0, f'{error} | {archive_error}'


if __name__ == '__main__':
    with ThreadPoolExecutor(20) as pool:
        rows = list(pool.map(fetch, inventory()))
    with LOCK.with_suffix('.tmp').open('w') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['repository', 'commit', 'status', 'working_tree_files', 'error'])
        writer.writerows(rows)
    LOCK.with_suffix('.tmp').replace(LOCK)
    print(f'{sum(r[2] != "failed" for r in rows)}/{len(rows)} downloaded')
