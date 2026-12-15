
from dotenv import load_dotenv
from langsmith import Client
from openevals.llm import create_llm_as_judge

from app.services.agent import run_agent_traced

load_dotenv(override=True)

client = Client()


# 1. Define the evaluation criteria
CUSTOM_CORRECTNESS_PROMPT = """
You are an expert evaluator for a book recommendation RAG system.

Evaluate whether the actual answer follows the expected behavior
for the user's question.

Evaluation rules:

1. Evaluate meaning, not exact wording.

2. If the expected behavior asks for relevant book recommendations,
   check whether the answer recommends books that address the
   requested topic.

3. Do not require exact book titles unless explicitly specified.

4. If the expected behavior requires clarification, the answer
   must ask the user for clarification rather than guessing.

5. If the expected behavior requires rejecting unsupported topics,
   the answer must not recommend unrelated books.

6. For multiple-topic questions, check whether the answer respects
   the requested topics.

7. Do not reward fabricated book information or unsupported claims.

8. Different wording is acceptable when the intended behavior
   is correctly followed.

User question:
{inputs}

Expected behavior:
{reference_outputs}

Actual result:
{outputs}

Return:
- True if the actual answer follows the expected behavior.
- False if the actual answer violates the expected behavior.

Provide a brief explanation.
"""


# 2. Create the LLM evaluator
correctness_evaluator = create_llm_as_judge(
    prompt=CUSTOM_CORRECTNESS_PROMPT,
    model="openai:gpt-4o",
    feedback_key="correctness"
)


# 3. Define the target function
def target(inputs: dict) -> dict:

    query = inputs["query"]

    result = run_agent_traced(query)

    return {
        "answer": result["answer"],
        "sources": result["sources"]
    }


# 4. Run the experiment
DATASET_NAME = "Book Recommendation RAG Evaluation - 25 Questions"

results = client.evaluate(
    target,
    data=DATASET_NAME,
    evaluators=[correctness_evaluator],
    experiment_prefix="Book-RAG-50-Question-Correctness"
)

print("Evaluation completed!")
print(results)
