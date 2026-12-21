import os

import argparse
import sys
import json
from pathlib import Path

import mlflow
import mlflow.pyfunc
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mlflow.models import ModelSignature
from mlflow.types import Schema, ColSpec

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
EXPERIMENT = "Smart-University-Assistant-RAG"
MODEL_NAME = "Smart-University-Assistant-RAG"




class UniversityRAGModel(mlflow.pyfunc.PythonModel):

    
    def load_context(self, context):
        import os
        from pathlib import Path
        from backend.services.rag import vector_store
        from backend.services.rag.rag_service import RAGService

        project_root = Path(
            os.environ.get("SMART_UNIVERSITY_ROOT", str(Path.cwd()))
        ).resolve()

        chroma_path = project_root / "storage" / "rag" / "chroma"

        if not (chroma_path / "chroma.sqlite3").is_file():
            raise FileNotFoundError(
                f"Base ChromaDB introuvable : {chroma_path}"
            )

        vector_store.CHROMA_PATH = chroma_path

        print(f"ChromaDB utilisee : {chroma_path}")

        self.rag = RAGService()
        self.top_k = 4


    def predict(self, context, model_input, params=None):

        results = []

        for question in model_input["question"]:

            response = self.rag.answer(
                str(question),
                top_k=self.top_k
            )

            results.append({
                "answer": response["answer"],
                "sources": json.dumps(
                    response.get("sources", []),
                    ensure_ascii=False
                )
            })

        return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', required=True)
    args = parser.parse_args()

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)

    client = mlflow.MlflowClient()

    best_run = client.get_run(args.run_id)

    signature = ModelSignature(
        inputs=Schema([
            ColSpec("string", "question")
        ]),
        outputs=Schema([
            ColSpec("string", "answer"),
            ColSpec("string", "sources")
        ])
    )

    with mlflow.start_run(
        run_name="Register-RAG-Best-Model"
    ):

        mlflow.log_params(best_run.data.params)
        mlflow.log_metrics(best_run.data.metrics)

        mlflow.set_tags({
            "evaluation_run_id": args.run_id,
            "selected_configuration": "top_k_4",
            "project": "Smart University Assistant",
            "author": "Taha El bal"
        })

        model_info = mlflow.pyfunc.log_model(
            name="rag_model",
            python_model=UniversityRAGModel(),
            code_paths=[str(ROOT / "backend")],
            signature=signature,
            pip_requirements=[
                "mlflow==3.18.2",
                "pandas",
                "numpy",
                "requests",
                "sentence-transformers",
                "chromadb"
            ]
        )

        version = mlflow.register_model(
            model_uri=model_info.model_uri,
            name=MODEL_NAME
        )

        client.update_model_version(
            name=MODEL_NAME,
            version=version.version,
            description=(
                "Pipeline RAG EMSI avec Top K = 4. "
                "Configuration selectionnee apres "
                "evaluation de 50 questions. "
                "Necessite Ollama et ChromaDB."
            )
        )

        client.set_model_version_tag(
            MODEL_NAME,
            version.version,
            "top_k",
            "4"
        )

        client.set_registered_model_alias(
            MODEL_NAME,
            "validation",
            version.version
        )

        print("\n==============================")
        print("MODELE ENREGISTRE AVEC SUCCES")
        print("==============================")
        print("Nom :", MODEL_NAME)
        print("Version :", version.version)
        print("Alias : validation")
        print("Top K : 4")
        print("Dashboard :", TRACKING_URI)


if __name__ == "__main__":
    main()
