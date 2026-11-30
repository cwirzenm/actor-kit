"""Call OpenAI: `generate` returns JSON that matches a schema, `decide` answers typed questions.

Callers write `llm.generate(...)`, not `from actor_kit.llm import generate`, so tests can
replace the module attribute.
"""

import functools
import json

from openai import AsyncOpenAI

GENERATE_MODEL = 'gpt-6-luna'
DECIDE_MODEL = 'gpt-6-luna'  # the only model Decisions supports


@functools.cache
def _client() -> AsyncOpenAI:
    """Build one client on first use. It reads `OPENAI_API_KEY` from the environment."""
    return AsyncOpenAI()


async def generate(prompt: str, schema: dict) -> dict:
    """Return the answer to `prompt` as a dict that matches the strict JSON `schema`.

    The caller writes the schema in strict form. Raises `RuntimeError` when the model
    refuses or the response is incomplete.
    """
    response = await _client().responses.create(
        model=GENERATE_MODEL,
        input=prompt,
        text={'format': {'type': 'json_schema', 'name': 'result', 'strict': True, 'schema': schema}},
    )
    if response.status == 'incomplete':
        raise RuntimeError(f'Incomplete response: {response.incomplete_details.reason}')
    for item in response.output:
        for content in item.content if item.type == 'message' else []:
            if content.type == 'refusal':
                raise RuntimeError(f'Refused: {content.refusal}')
    return json.loads(response.output_text)


async def decide(input: str | dict, questions: list[dict]) -> list[dict]:
    """Return one answer dict per question, in order.

    A dict `input` is sent as JSON in one user message. A refused question comes back as an
    answer with `type` "refusal", so the other answers are kept.
    """
    if isinstance(input, dict):
        input = [{'role': 'user', 'content': [{'type': 'input_json', 'data': input}]}]
    decision = await _client().decisions.create(model=DECIDE_MODEL, input=input, questions=questions)
    return [answer.model_dump() for answer in decision.answers]
