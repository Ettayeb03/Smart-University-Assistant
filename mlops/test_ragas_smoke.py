import asyncio

from ragas import SingleTurnSample
from ragas.metrics import Faithfulness
from ragas.llms import LangchainLLMWrapper
from langchain_ollama import ChatOllama

async def main():
    llm = ChatOllama(
        model="qwen2.5:3b",
        temperature=0,
        num_ctx=8192,
    )

    evaluator = LangchainLLMWrapper(llm)

    metric = Faithfulness(llm=evaluator)

    sample = SingleTurnSample(
        user_input="En quelle annee EMSI a-t-elle ete fondee ?",
        response="EMSI a ete fondee en 1986.",
        retrieved_contexts=[
            "EMSI est une ecole fondee en 1986 au Maroc."
        ],
        reference="1986."
    )

    score = await metric.single_turn_ascore(sample)

    print("=" * 50)
    print("TEST RAGAS - FAITHFULNESS")
    print("=" * 50)
    print("Score :", score)

if __name__ == "__main__":
    asyncio.run(main())
