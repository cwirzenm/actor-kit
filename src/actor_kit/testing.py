"""Test helpers for Actors that use actor_kit."""

import pytest

from actor_kit import llm


class FakeLLM:
    """Replace `llm.generate` and `llm.decide` with functions the test writes.

    `on_generate(prompt, schema)` returns a dict. `on_decide(input, questions)` returns one
    answer per question. The functions answer from their arguments, so concurrent calls may
    arrive in any order. A call the test did not supply a function for fails the test. The
    failure is `pytest.fail`, which `except Exception` does not catch, so code that drops a
    failed call still lets it reach the test.
    """

    def __init__(self, on_generate=None, on_decide=None):
        self.on_generate = on_generate
        self.on_decide = on_decide

    def install(self, monkeypatch) -> None:
        """Replace the two functions on the `actor_kit.llm` module for one test."""
        monkeypatch.setattr(llm, 'generate', self._generate)
        monkeypatch.setattr(llm, 'decide', self._decide)

    async def _generate(self, prompt: str, schema: dict) -> dict:
        if self.on_generate is None:
            pytest.fail('llm.generate was called, but the test gave no on_generate')
        return self.on_generate(prompt, schema)

    async def _decide(self, input: str | dict, questions: list[dict]) -> list[dict]:
        if self.on_decide is None:
            pytest.fail('llm.decide was called, but the test gave no on_decide')
        answers = self.on_decide(input, questions)
        if len(answers) != len(questions):
            pytest.fail(f'on_decide returned {len(answers)} answers for {len(questions)} questions')
        return answers
