import os

from evaluate import evaluate

def main():
    for top_k in [1, 2, 3, 4]:
        print("\n" + "=" * 50)
        print(f"EVALUATION RAG - TOP K = {top_k}")
        print("=" * 50)

        evaluate(top_k=top_k)

    print("\nToutes les evaluations sont terminees.")
    print("Dashboard :", os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000"))


if __name__ == "__main__":
    main()
