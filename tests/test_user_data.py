import json

from assistant import storage, user_data


def test_delete_user_data_removes_only_that_user(monkeypatch, tmp_path):
    docs = {path: {"web-a": ["x"], "web-b": ["y"]} for path, _ in user_data._STORES}
    monkeypatch.setattr(storage, "load_json", lambda p: json.loads(json.dumps(docs[p])))
    monkeypatch.setattr(storage, "save_json", lambda p, d: docs.__setitem__(p, d))
    backup = tmp_path / "watchlists.1.json"
    backup.write_text(json.dumps({"web-a": ["x"], "web-b": ["y"]}))
    monkeypatch.setattr(storage, "_backups_for", lambda p: [str(backup)])
    monkeypatch.setattr(user_data, "CONVERSATION_DIR", str(tmp_path))
    (tmp_path / "web-a.json").write_text("{}")

    removed = user_data.delete_user_data("web-a")

    assert all(d == {"web-b": ["y"]} for d in docs.values())
    assert json.loads(backup.read_text()) == {"web-b": ["y"]}
    assert not (tmp_path / "web-a.json").exists()
    assert "chat history" in removed and len(removed) == len(user_data._STORES) + 1
