import json
import os

from assistant import db, storage


def _fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATABASE_PATH", str(tmp_path / "kronos.sqlite3"))
    monkeypatch.setattr(db, "_initialized", False)
    db.init_db(migrate_json=False)


def test_storage_reads_sqlite_first_and_writes_json_mirror(tmp_path, monkeypatch):
    _fresh_db(tmp_path, monkeypatch)
    path = str(tmp_path / "watchlists.json")
    monkeypatch.setattr(storage, "BACKUP_DIR", str(tmp_path / "backups"))
    os.makedirs(storage.BACKUP_DIR)
    db.kv_set(path, {"source": "sqlite"})
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"source": "file"}, f)

    assert storage.load_json(path) == {"source": "sqlite"}
    storage.save_json(path, {"source": "updated"})
    assert db.kv_get(path) == {"source": "updated"}
    with open(path, encoding="utf-8") as f:
        assert json.load(f) == {"source": "updated"}
    assert storage.list_backups(path)


def test_storage_promotes_legacy_json_to_sqlite(tmp_path, monkeypatch):
    _fresh_db(tmp_path, monkeypatch)
    path = str(tmp_path / "legacy.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"legacy": True}, f)
    assert storage.load_json(path) == {"legacy": True}
    assert db.kv_get(path) == {"legacy": True}


def test_startup_migration_imports_existing_json_documents(tmp_path, monkeypatch):
    data_dir = tmp_path / "assistant_data"
    data_dir.mkdir()
    legacy_path = data_dir / "watchlists.json"
    legacy_path.write_text('{"migrated": true}', encoding="utf-8")
    monkeypatch.setattr(db, "DATABASE_PATH", str(tmp_path / "kronos.sqlite3"))
    monkeypatch.setattr(db, "DATA_DIR", str(data_dir))
    monkeypatch.setattr(db, "_initialized", False)

    db.init_db(migrate_json=True)
    assert db.kv_get(str(legacy_path)) == {"migrated": True}
