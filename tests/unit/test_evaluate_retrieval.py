import json

from scripts.evaluate_retrieval import BM25, fold, main, run, tokenize

CORPUS_ROWS = [
    {"document_id": "f", "title": "Frais", "category": "frais", "url": "https://emsi.ma/frais-et-financement/",
     "collected_at": "2026-12-04", "text": "Frais de scolarité : 44 100 Dh par an pour le cycle ingénieur. Bourses de mérite."},
    {"document_id": "c", "title": "Contact", "category": "contact", "url": "https://emsi.ma/contact/",
     "collected_at": "2026-12-04", "text": "Téléphone Casablanca Maarif : 05 22 99 23 23, adresse Bir Anzarane."},
]
CASES = {"cases": [
    {"id": "q1", "question": "Quels sont les frais de scolarité ?", "expected_categories": ["frais"], "expected_keywords": ["44 100"]},
    {"id": "q2", "question": "Quel est le téléphone de Casablanca ?", "expected_categories": ["contact"], "expected_keywords": ["05 22 99 23 23"]},
]}


def setup_files(tmp_path, rows=CORPUS_ROWS, cases=CASES):
    corpus, dataset = tmp_path / "c.jsonl", tmp_path / "d.json"
    corpus.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    dataset.write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
    return corpus, dataset


def test_fold_and_tokenize_remove_accents_and_stopwords():
    assert fold("Ingénierie ÉCOLE") == "ingenierie ecole"
    assert tokenize("Quels sont les frais de l'école ?") == ["frais", "ecole"]


def test_bm25_ranks_relevant_document_first():
    bm25 = BM25(["les frais de scolarité", "adresse du campus", "bourses d'excellence"])
    assert bm25.rank("frais scolarité")[0][0] == 0
    assert bm25.rank("campus")[0][0] == 1


def test_run_passes_on_good_corpus_and_writes_reports(tmp_path):
    corpus, dataset = setup_files(tmp_path)
    report = run(corpus, dataset, k=3, min_hit_rate=0.8, report_dir=tmp_path / "rep")
    assert report["gate_passed"] and report["metrics"]["hit_rate"] == 1.0
    assert (tmp_path / "rep" / "retrieval_eval.json").is_file()
    assert "SUCCÈS" in (tmp_path / "rep" / "retrieval_eval.md").read_text(encoding="utf-8")


def test_gate_fails_when_corpus_loses_information(tmp_path):
    """Un corpus rafraîchi sans les frais doit être refusé par la CT."""
    degraded = [CORPUS_ROWS[1]]
    corpus, dataset = setup_files(tmp_path, rows=degraded)
    report = run(corpus, dataset, k=3, min_hit_rate=0.8, report_dir=None)
    assert report["metrics"]["hit_rate"] == 0.5
    assert not report["gate_passed"]


def test_main_exit_codes(tmp_path, monkeypatch, capsys):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    good_corpus, dataset = setup_files(tmp_path)
    assert main(["--corpus", str(good_corpus), "--dataset", str(dataset), "--k", "3"]) == 0
    assert "Évaluation continue" in summary.read_text(encoding="utf-8")
    assert main(["--corpus", str(good_corpus), "--dataset", str(dataset), "--min-hit-rate", "1.1"]) == 1


def test_real_corpus_meets_quality_gate():
    """Garde-fou CT sur le corpus versionné (seuil identique à ct.yml)."""
    report = run(
        corpus=__import__("scripts.index_emsi_rag", fromlist=["DATA_PATH"]).DATA_PATH,
        dataset=__import__("scripts.evaluate_retrieval", fromlist=["DATASET_PATH"]).DATASET_PATH,
        k=5, min_hit_rate=0.8, report_dir=None,
    )
    assert report["gate_passed"], report["metrics"]
