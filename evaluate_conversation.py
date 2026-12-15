
from dotenv import load_dotenv
from langsmith import Client
from openevals.llm import create_llm_as_judge

from app.services.contextual_rewriter import rewrite_contextual_query

load_dotenv(override=True)

client = Client()

DATASET_NAME = "Book Recommendation Conversation Evaluation - 20 Questions"


CUSTOM_REWRITING_PROMPT = """
You are an expert evaluator for conversational query rewriting.

Evaluate whether the actual rewritten query correctly represents
the user's latest question using the available conversation history.

Evaluation rules:

1. Evaluate semantic meaning, not exact wording.

2. For contextual follow-ups, check whether the relevant topic
   and constraints from conversation history are preserved.

3. For topic changes, check whether the new topic replaces
   the previous topic.

4. For ambiguous requests, check whether the rewriting preserves
   the ambiguity rather than inventing a topic or assuming intent.

5. For independent questions, check whether the latest question
   remains independent of unrelated previous conversation.

6. Do not reward invented information or unsupported assumptions.

7. Different wording is acceptable if the intended meaning
   is preserved.

Conversation history and latest question:
{inputs}

Expected rewritten query or behavior:
{reference_outputs}

Actual rewritten query:
{outputs}

Return:
- True if the actual rewriting follows the expected behavior.
- False if it introduces incorrect context, loses important meaning,
  or makes unsupported assumptions.

Provide a brief explanation.
"""


rewriting_evaluator = create_llm_as_judge(
    prompt=CUSTOM_REWRITING_PROMPT,
    model="openai:gpt-4o",
    feedback_key="rewriting_correctness"
)


def target(inputs: dict) -> dict:

    history = inputs["history"]
    query = inputs["query"]

    rewritten_query = rewrite_contextual_query(
        query,
        history
    )

    return {
        "rewritten_query": rewritten_query
    }


results =client.evaluate(
    target,
    data=DATASET_NAME,
    evaluators=[rewriting_evaluator],
    experiment_prefix="Book-Conversation-Rewriting"
)

print("Conversation evaluation completed!")
print(results)
