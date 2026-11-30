"""Restore recoverable historical source files, verifying the recorded SHA-256."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from pathlib import Path
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def restore(row):
    dest = ROOT / 'sources/.history' / row['repository'] / row['path']
    digest = row['sha256']
    if dest.is_file() and sha256(dest.read_bytes()).hexdigest() == digest:
        return True
    urls = [row['source'], f'https://archive.softwareheritage.org/api/1/content/sha256:{digest}/raw/']
    for url in filter(None, urls):
        try:
            with urlopen(url, timeout=20) as response:
                data = response.read()
            if sha256(data).hexdigest() != digest:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as file:
                file.write(data)
            Path(file.name).replace(dest)
            return True
        except OSError:
            continue
    return False


if __name__ == '__main__':
    with (ROOT / 'historic-files.csv').open() as file:
        rows = list(csv.DictReader(file))
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(restore, rows))
    print(f'{sum(results)}/{len(rows)} historical files verified')
    for row, ok in zip(rows, results):
        if row['status'] == 'verified' and not ok:
            raise SystemExit(f"Missing previously verified file: {row['repository']}/{row['path']}")
