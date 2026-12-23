import re
import unicodedata


def detect_refusal(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(
        c for c in text if not unicodedata.combining(c)
    )
    text = text.replace("\u2019", "'")
    patterns = [
        r"ne sont pas (?:disponibles|fournies|mentionnees)",
        r"n'est pas (?:disponible|fournie|mentionnee)",
        r"ne figurent pas",
        r"ne contiennent aucune information",
        r"information.{0,50}(?:pas disponible|introuvable|non disponible)",
        r"(?:aucune|pas d').{0,30}information",
        r"je n'ai pas trouve",
        r"je ne (?:peux|dispose|sais)",
        r"ne contient aucune",
        r"ne figure pas",
        r"n'est pas mentionn",
        r"ne mentionnent pas",
        r"pas d'information pertinente",
    ]
    return any(re.search(p, text) for p in patterns)
