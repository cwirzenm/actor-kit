import pytest

from actor_kit import llm
from actor_kit.testing import FakeLLM

pytestmark = pytest.mark.anyio

QUESTIONS = [{'type': 'predicate', 'name': 'is_complaint', 'instructions': 'Is the review a complaint?'}]


async def test_fake_llm_answers_through_the_llm_module(monkeypatch):
    def on_generate(prompt, schema):
        return {'themes': [prompt.upper()], 'keys': sorted(schema)}

    def on_decide(input, questions):
        return [
            {'type': 'predicate', 'name': q['name'], 'probability': 0.9 if 'slow' in input else 0.1} for q in questions
        ]

    FakeLLM(on_generate, on_decide).install(monkeypatch)

    assert await llm.generate('pricing', {'type': 'object'}) == {'themes': ['PRICING'], 'keys': ['type']}
    assert await llm.decide('slow support', QUESTIONS) == [
        {'type': 'predicate', 'name': 'is_complaint', 'probability': 0.9}
    ]
    assert await llm.decide('great tool', QUESTIONS) == [
        {'type': 'predicate', 'name': 'is_complaint', 'probability': 0.1}
    ]


async def drop_failures(call):
    """Await `call` the way the Actor's Tag step does: an exception drops the review."""
    try:
        return await call
    except Exception:  # noqa: BLE001 - the Tag step drops a review on any error
        return 'dropped'


@pytest.mark.parametrize('answers', [[], [{'type': 'refusal'}, {'type': 'refusal'}]], ids=['too-few', 'too-many'])
async def test_fake_llm_wrong_answer_count_fails_the_test(monkeypatch, answers):
    FakeLLM(on_decide=lambda input, questions: answers).install(monkeypatch)

    with pytest.raises(pytest.fail.Exception, match=f'^on_decide returned {len(answers)} answers for 1 questions$'):
        await drop_failures(llm.decide('slow support', QUESTIONS))


@pytest.mark.parametrize(
    ('fake', 'call', 'message'),
    [
        (
            FakeLLM(on_decide=lambda input, questions: []),
            lambda: llm.generate('pricing', {'type': 'object'}),
            '^llm.generate was called, but the test gave no on_generate$',
        ),
        (
            FakeLLM(on_generate=lambda prompt, schema: {}),
            lambda: llm.decide('slow support', QUESTIONS),
            '^llm.decide was called, but the test gave no on_decide$',
        ),
    ],
    ids=['generate', 'decide'],
)
async def test_fake_llm_call_without_a_function_fails_the_test(monkeypatch, fake, call, message):
    fake.install(monkeypatch)

    with pytest.raises(pytest.fail.Exception, match=message):
        await drop_failures(call())
