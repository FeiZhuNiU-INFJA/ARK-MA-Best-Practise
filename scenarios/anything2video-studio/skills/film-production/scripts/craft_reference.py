"""Read the pinned production library. Uses the standard library, never runs source files."""
import argparse
import csv
from pathlib import Path
import sys
from zipfile import ZipFile

LIBRARY = Path(__file__).resolve().parents[1] / "references/library"


def entries():
    with (LIBRARY / "skills.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def identity(row):
    return row["repository"] + "/" + row["path"]


def find(args):
    seen = set()
    results = []
    for row in entries():
        key = identity(row)
        terms = (key + " " + row["topic"] + " " + row["name"] + " " + row["headings"]).casefold()
        if not all(word.casefold() in terms for word in args.words):
            continue
        if args.repo and row["repository"].casefold() != args.repo.casefold():
            continue
        if args.offline and row["reading"] != "offline":
            continue
        results.append(row)
    results.sort(key=lambda row: (row["reading"] != "offline", len(row["path"].split("/")), identity(row)))
    for row in results:
        signature = row["sha256"] or row["source"]
        if not args.all_paths and signature in seen:
            continue
        print(f'{identity(row)}\t{row["topic"]}\t{row["reading"]}\t{row["commit"]}')
        seen.add(signature)
        if not args.all_paths and len(seen) >= args.limit:
            break


def read(args):
    repository = "/".join(args.key.split("/")[:2])
    if args.commit and not any(row["repository"] == repository and row["commit"] == args.commit
                               for row in entries()):
        raise ValueError("Version is outside the bundled library")
    with ZipFile(LIBRARY / "originals.zip") as bundle:
        if args.key not in bundle.namelist():
            raise ValueError("File is outside the bundled library")
        sys.stdout.buffer.write(bundle.read(args.key))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    search = actions.add_parser("find")
    search.add_argument("words", nargs="*")
    search.add_argument("--repo")
    search.add_argument("--offline", action="store_true")
    search.add_argument("--all-paths", action="store_true", help="include mirrors, versions and all matching paths")
    search.add_argument("--limit", type=int, default=12)
    lookup = actions.add_parser("read")
    lookup.add_argument("key")
    lookup.add_argument("--commit", help="check the pinned version of a bundled document")
    listing = actions.add_parser("files", help="list bundled paths, including companion chapters and licenses")
    listing.add_argument("prefix", nargs="?", default="")
    args = parser.parse_args()
    if args.action == "files":
        with ZipFile(LIBRARY / "originals.zip") as bundle:
            for name in bundle.namelist():
                if name.startswith(args.prefix):
                    print(name)
    elif args.action == "read":
        read(args)
    else:
        find(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        sys.exit(str(error))
