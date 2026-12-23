import asyncio
import json
import time
from pathlib import Path

from ragas import SingleTurnSample
from ragas.metrics import Faithfulness
from ragas.llms import LangchainLLMWrapper
from langchain_ollama import ChatOllama

REPORT = Path(
    "mlops/reports/ragas/"
    "ragas_top_k_4_20261223_111910_172747_results.json"
)

async def main():

    data = json.loads(REPORT.read_text(encoding="utf-8"))

    samples = [
        (
            "CONTROL_CORRECT",
            SingleTurnSample(
                user_input="En quelle annee EMSI a-t-elle ete fondee ?",
                response="EMSI a ete fondee en 1986.",
                retrieved_contexts=[
                    "EMSI est une ecole fondee en 1986 au Maroc."
                ],
            ),
        ),
        (
            "CONTROL_INCORRECT",
            SingleTurnSample(
                user_input="En quelle annee EMSI a-t-elle ete fondee ?",
                response="EMSI a ete fondee en 2020.",
                retrieved_contexts=[
                    "EMSI est une ecole fondee en 1986 au Maroc."
                ],
            ),
        ),
    ]

    for item in data:
        samples.append(
            (
                item["id"],
                SingleTurnSample(
                    user_input=item["question"],
                    response=item["response"],
                    retrieved_contexts=item["retrieved_contexts"],
                    reference=item["reference"],
                ),
            )
        )

    results = []

    for model in ["qwen2.5:3b", "qwen2.5:7b"]:

        print("\n" + "=" * 50)
        print("JUDGE:", model)
        print("=" * 50)

        llm = LangchainLLMWrapper(
            ChatOllama(
                model=model,
                temperature=0,
                num_ctx=8192,
            )
        )

        metric = Faithfulness(llm=llm)

        for sample_id, sample in samples:

            start = time.perf_counter()

            try:
                score = float(
                    await metric.single_turn_ascore(sample)
                )

                print(f"{sample_id}: {score:.4f}")

                results.append({
                    "model": model,
                    "id": sample_id,
                    "faithfulness": score,
                    "duration": time.perf_counter() - start,
                })

            except Exception as exc:
                print(f"{sample_id}: ERREUR - {exc}")

                results.append({
                    "model": model,
                    "id": sample_id,
                    "faithfulness": None,
                    "error": str(exc),
                })

    output = Path(
        "mlops/reports/ragas/faithfulness_diagnostic.json"
    )

    output.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    print("\nRapport:", output)


if __name__ == "__main__":
    asyncio.run(main())
