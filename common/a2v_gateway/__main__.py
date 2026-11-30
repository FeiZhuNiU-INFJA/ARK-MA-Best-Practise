"""Shared command-line entry point for the Feishu video gateways."""
import argparse
import sys

from . import PROFILES, launch


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False,
                                     epilog="With --profile, run --help for gateway options.")
    parser.add_argument("--profile", choices=PROFILES)
    args, remaining = parser.parse_known_args()
    if args.profile is None and remaining == ["--help"]:
        parser.print_help()
        return
    if args.profile is None:
        parser.error("choose a gateway with --profile " + " or ".join(PROFILES))
    sys.argv[1:] = remaining
    launch(args.profile)


if __name__ == "__main__":
    main()
