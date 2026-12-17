import json

from db_backup_snapshot import SnapshotStore
from db_backup_snapshot.cli import main


def make_tree(base, files):
    for rel, content in files.items():
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def test_dedup_diff_restore_verify(tmp_path):
    src = tmp_path / "src"
    make_tree(src, {"a.txt": "hello", "sub/b.txt": "world"})
    store = SnapshotStore(tmp_path / "store")
    first = store.snapshot(src, "v1")
    assert first["new_chunks"] == 2
    make_tree(src, {"a.txt": "hello", "sub/b.txt": "changed!", "c.txt": "new"})
    second = store.snapshot(src, "v2")
    assert second["new_chunks"] == 2  # b changed + c new; a deduped
    diff = store.diff("v1", "v2")
    assert diff["added"] == ["c.txt"]
    assert diff["changed"] == ["sub/b.txt"]
    target = tmp_path / "restored"
    store.restore("v1", target)
    assert (target / "sub/b.txt").read_text() == "world"
    assert store.verify("v2")["ok"] is True


def test_cli(tmp_path, capsys):
    src = tmp_path / "src"
    make_tree(src, {"x.txt": "data"})
    store_dir = str(tmp_path / "store")
    assert main(["--store", store_dir, "snapshot", str(src), "--name", "s1", "--json"]) == 0
    capsys.readouterr()
    assert main(["--store", store_dir, "list", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["snapshots"] == ["s1"]
