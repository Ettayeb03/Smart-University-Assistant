import pytest

from mlops.ragas_utils import detect_refusal


@pytest.mark.parametrize("response", [
    "Je n'ai pas trouve d'information pertinente.",
    "Je n'ai pas d'information sur votre emploi du temps.",
    "Les informations ne sont pas disponibles.",
    "Les informations ne sont pas fournies.",
    "Le document ne contient aucune information.",
    "Je ne dispose pas de cette information.",
])
def test_refusal_detected(response):
    assert detect_refusal(response) is True


@pytest.mark.parametrize("response", [
    "EMSI a ete fondee en 1986.",
    "Les campus sont a Marrakech et Rabat.",
    "Les frais annuels sont de 40500 DH.",
    "Le cycle preparatoire dure deux ans.",
    "Le MLOps figure dans le programme IA Data.",
    "Les informations sont disponibles.",
])
def test_normal_answer(response):
    assert detect_refusal(response) is False
