"""Incremental content-addressed snapshotter with deduplicated chunks."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path


def _hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _hash_file(path):
    return _hash_bytes(Path(path).read_bytes())


class SnapshotStore:
    def __init__(self, root):
        self.root = Path(root)
        self.chunks = self.root / "chunks"
        self.manifests = self.root / "manifests"
        self.chunks.mkdir(parents=True, exist_ok=True)
        self.manifests.mkdir(parents=True, exist_ok=True)

    def _store_chunk(self, data):
        digest = _hash_bytes(data)
        target = self.chunks / digest
        if not target.exists():
            target.write_bytes(data)
        return digest

    def snapshot(self, source_dir, name):
        source = Path(source_dir)
        entries = []
        total_new = 0
        for file_path in sorted(source.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(source).as_posix()
            data = file_path.read_bytes()
            existed = (self.chunks / _hash_bytes(data)).exists()
            digest = self._store_chunk(data)
            if not existed:
                total_new += 1
            entries.append({"path": rel, "sha256": digest, "size": len(data)})
        manifest = {"name": str(name), "files": entries}
        path = self.manifests / f"{name}.json"
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return {
            "name": str(name),
            "files": len(entries),
            "new_chunks": total_new,
            "manifest": str(path),
        }

    def list_snapshots(self):
        return sorted(p.stem for p in self.manifests.glob("*.json"))

    def restore(self, name, target_dir):
        manifest_path = self.manifests / f"{name}.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"unknown snapshot: {name}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        target = Path(target_dir)
        restored = 0
        for entry in manifest.get("files", []):
            chunk = self.chunks / entry["sha256"]
            dest = target / entry["path"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(chunk, dest)
            if _hash_file(dest) != entry["sha256"]:
                raise OSError(f"checksum mismatch restoring {entry['path']}")
            restored += 1
        return {"name": str(name), "restored": restored}

    def verify(self, name):
        manifest_path = self.manifests / f"{name}.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        missing = []
        corrupt = []
        for entry in manifest.get("files", []):
            chunk = self.chunks / entry["sha256"]
            if not chunk.exists():
                missing.append(entry["path"])
            elif _hash_file(chunk) != entry["sha256"]:
                corrupt.append(entry["path"])
        return {
            "ok": not missing and not corrupt,
            "missing": missing,
            "corrupt": corrupt,
            "files": len(manifest.get("files", [])),
        }

    def diff(self, name_a, name_b):
        def load(name):
            data = json.loads((self.manifests / f"{name}.json").read_text(encoding="utf-8"))
            return {e["path"]: e["sha256"] for e in data.get("files", [])}

        a, b = load(name_a), load(name_b)
        return {
            "added": sorted(set(b) - set(a)),
            "removed": sorted(set(a) - set(b)),
            "changed": sorted(p for p in set(a) & set(b) if a[p] != b[p]),
        }

    def prune_unreferenced(self):
        referenced = set()
        for manifest_path in self.manifests.glob("*.json"):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            referenced.update(e["sha256"] for e in manifest.get("files", []))
        removed = 0
        for chunk in self.chunks.iterdir():
            if chunk.name not in referenced:
                chunk.unlink()
                removed += 1
        return {"removed_chunks": removed}
