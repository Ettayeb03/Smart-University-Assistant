import json

from scripts.corpus_changed import content_changed, main

ROW = {"url": "https://emsi.ma/campus/", "title": "Campus", "text": "20 sites", "collected_at": "2026-12-04"}


def write(path, *rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def test_only_collection_date_change_is_not_a_change(tmp_path):
    old = write(tmp_path / "old.jsonl", ROW)
    new = write(tmp_path / "new.jsonl", {**ROW, "collected_at": "2026-12-11"})
    assert content_changed(old, new) is False


def test_text_change_or_new_page_is_a_change(tmp_path):
    old = write(tmp_path / "old.jsonl", ROW)
    assert content_changed(old, write(tmp_path / "a.jsonl", {**ROW, "text": "21 sites"})) is True
    assert content_changed(old, write(tmp_path / "b.jsonl", ROW, {**ROW, "url": "https://emsi.ma/x/"})) is True
    assert content_changed(tmp_path / "absent.jsonl", old) is True


def test_main_writes_github_output(tmp_path, monkeypatch, capsys):
    out = tmp_path / "gh_output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    old, new = write(tmp_path / "o.jsonl", ROW), write(tmp_path / "n.jsonl", {**ROW, "text": "autre"})
    assert main([str(old), str(new)]) == 0
    assert out.read_text(encoding="utf-8") == "changed=true\n"
    assert main(["seul-argument"]) == 2
