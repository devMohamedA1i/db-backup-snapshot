# db-backup-snapshot

Incremental content-addressed snapshotter storing each unique file content once as a SHA-256 chunk, with manifests, diff, and verified restore. Written in Python for storage engines, SQLite internals, and caching, it runs locally and its test suite is fully testable offline.

## Problem

Full-copy backups waste space on unchanged files. Content addressing dedupes identical bytes across snapshots; manifests pin paths to chunk hashes for integrity-checked restores.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Snapshot a directory:

```bash
db-backup-snapshot --store ./backups snapshot ./app --name v1 --json
```

3. Verify + list:

```bash
db-backup-snapshot --store ./backups verify --name v1 --json
```

## Architecture

Chunks live by digest under `chunks/`; manifests (`name.json`) map relative paths to digests/sizes. Restore copies chunks back verifying hashes; prune deletes unreferenced chunks.

## Usage

```python
from db_backup_snapshot import SnapshotStore

store = SnapshotStore("./backups")
store.snapshot("./app", "v1")
print(store.verify("v1")["ok"])
```

CLI flags: required `--store DIR`, subcommands `snapshot SRC --name`, `restore --name --target`, `verify --name`, `list`.

## License

Apache-2.0. See [LICENSE](LICENSE).
