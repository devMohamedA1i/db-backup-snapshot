"""CLI for db-backup-snapshot."""

from __future__ import annotations

import argparse
import json

from . import __version__
from .core import SnapshotStore


def build_parser():
    p = argparse.ArgumentParser(prog="db-backup-snapshot", description="Snapshot store.")
    p.add_argument("--store", required=True)
    sub = p.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot")
    snap.add_argument("source")
    snap.add_argument("--name", required=True)
    rest = sub.add_parser("restore")
    rest.add_argument("--name", required=True)
    rest.add_argument("--target", required=True)
    ver = sub.add_parser("verify")
    ver.add_argument("--name", required=True)
    lst = sub.add_parser("list")
    lst.add_argument("--json", action="store_true")
    for cmd in (snap, rest, ver):
        cmd.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    store = SnapshotStore(args.store)
    if args.command == "snapshot":
        result = store.snapshot(args.source, args.name)
    elif args.command == "restore":
        result = store.restore(args.name, args.target)
    elif args.command == "verify":
        result = store.verify(args.name)
    else:
        result = {"snapshots": store.list_snapshots()}
    print(json.dumps(result, indent=2) if getattr(args, "json", False) else result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
