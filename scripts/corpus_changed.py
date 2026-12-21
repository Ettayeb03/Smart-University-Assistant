"""Compare deux corpus EMSI et indique si le CONTENU a changé.

Le scraper réécrit `collected_at` à chaque exécution : comparer les fichiers bruts
produirait donc un commit hebdomadaire inutile. On compare le texte, le titre et l'URL.

Usage : python scripts/corpus_changed.py ANCIEN.jsonl NOUVEAU.jsonl
Écrit `changed=true|false` dans $GITHUB_OUTPUT (si défini) et l'affiche.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def fingerprint(path: Path) -> set[tuple[str, str, str]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {(r.get("url", ""), r.get("title", ""), r.get("text", "")) for r in rows}


def content_changed(old: Path, new: Path) -> bool:
    if not old.is_file():
        return True
    return fingerprint(old) != fingerprint(new)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(__doc__)
        return 2
    changed = content_changed(Path(args[0]), Path(args[1]))
    line = f"changed={'true' if changed else 'false'}"
    print(line)
    output = os.getenv("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
