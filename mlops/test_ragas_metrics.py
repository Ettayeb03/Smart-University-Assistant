import asyncio

from ragas import SingleTurnSample
from ragas.metrics import (
    Faithfulness,
    ResponseRelevancy,
    LLMContextPrecisionWithReference,
    LLMContextRecall,
)
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_ollama import ChatOllama
from langchain_huggingface import HuggingFaceEmbeddings

async def main():

    llm = LangchainLLMWrapper(
        ChatOllama(
            model="qwen2.5:3b",
            temperature=0,
            num_ctx=8192,
        )
    )

    embeddings = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
    )

    sample = SingleTurnSample(
        user_input="En quelle annee EMSI a-t-elle ete fondee ?",
        response="EMSI a ete fondee en 1986.",
        retrieved_contexts=[
            "EMSI est une ecole fondee en 1986 au Maroc."
        ],
        reference="EMSI a ete fondee en 1986."
    )

    metrics = {
        "Faithfulness": Faithfulness(llm=llm),
        "Answer Relevancy": ResponseRelevancy(
            llm=llm, embeddings=embeddings
        ),
        "Context Precision": LLMContextPrecisionWithReference(
            llm=llm
        ),
        "Context Recall": LLMContextRecall(llm=llm),
    }

    print("=" * 50)
    print("RAGAS - TEST DES 4 METRIQUES")
    print("=" * 50)

    for name, metric in metrics.items():
        try:
            score = await metric.single_turn_ascore(sample)
            print(f"{name}: {score}")
        except Exception as e:
            print(f"{name}: ERREUR - {e}")

if __name__ == "__main__":
    asyncio.run(main())
