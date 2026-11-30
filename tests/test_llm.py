import json

import httpx2
import pytest
from openai import AsyncOpenAI

from actor_kit import llm

pytestmark = pytest.mark.anyio

SCHEMA = {
    'type': 'object',
    'properties': {'themes': {'type': 'array', 'items': {'type': 'string'}}},
    'required': ['themes'],
    'additionalProperties': False,
}

QUESTIONS = [
    {'type': 'predicate', 'name': 'is_complaint', 'instructions': 'Is the review a complaint?'},
    {
        'type': 'choice',
        'name': 'theme',
        'instructions': 'Which theme fits?',
        'choices': [{'value': 'pricing'}, {'value': 'support'}],
    },
]


def message(*content: dict) -> dict:
    return {'type': 'message', 'id': 'msg_1', 'role': 'assistant', 'status': 'completed', 'content': list(content)}


def output_text(text: str) -> dict:
    return {'type': 'output_text', 'text': text, 'annotations': []}


@pytest.fixture
def openai_server(monkeypatch):
    """Serve one canned JSON body to a real OpenAI client and record the requests it sends."""

    def install(body: dict) -> list:
        requests = []

        def handle(request):
            requests.append((request.url.path, json.loads(request.content)))
            return httpx2.Response(200, json=body)

        http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handle))
        client = AsyncOpenAI(
            api_key='test-key', base_url='https://api.openai.test/v1', max_retries=0, http_client=http_client
        )
        monkeypatch.setattr(llm, '_client', lambda: client)
        return requests

    return install


async def test_generate_sends_a_strict_schema_and_returns_the_parsed_json(openai_server):
    requests = openai_server(
        {
            'id': 'resp_1',
            'object': 'response',
            'status': 'completed',
            'output': [
                message(output_text('{"themes": '), output_text('["pricing", "support"]}')),
            ],
        }
    )

    result = await llm.generate('Name the themes.', SCHEMA)

    assert result == {'themes': ['pricing', 'support']}
    assert requests == [
        (
            '/v1/responses',
            {
                'model': 'gpt-6-luna',
                'input': 'Name the themes.',
                'text': {'format': {'type': 'json_schema', 'name': 'result', 'strict': True, 'schema': SCHEMA}},
            },
        )
    ]


async def test_generate_refusal_raises(openai_server):
    openai_server(
        {
            'id': 'resp_1',
            'object': 'response',
            'status': 'completed',
            'output': [
                {'type': 'reasoning', 'id': 'rs_1', 'summary': []},
                message({'type': 'refusal', 'refusal': 'I cannot help with that.'}),
            ],
        }
    )

    with pytest.raises(RuntimeError, match=r'^Refused: I cannot help with that\.$'):
        await llm.generate('Name the themes.', SCHEMA)


@pytest.mark.parametrize(
    ('fields', 'message_text'),
    [
        (
            {'status': 'incomplete', 'incomplete_details': {'reason': 'max_output_tokens'}},
            'Response incomplete: max_output_tokens',
        ),
        (
            {'status': 'failed', 'error': {'code': 'server_error', 'message': 'The model failed.'}},
            'Response failed: The model failed.',
        ),
        ({'status': 'incomplete'}, 'Response incomplete: no reason given'),
    ],
    ids=['incomplete', 'failed', 'no-reason'],
)
async def test_generate_unfinished_response_raises(openai_server, fields, message_text):
    openai_server(
        {'id': 'resp_1', 'object': 'response', 'output': [message(output_text('{"themes": ["pri'))], **fields}
    )

    with pytest.raises(RuntimeError) as raised:
        await llm.generate('Name the themes.', SCHEMA)

    assert str(raised.value) == message_text


DECISION = {
    'model': 'gpt-6-luna',
    'answers': [
        {'type': 'predicate', 'name': 'is_complaint', 'probability': 0.91},
        {'type': 'refusal', 'name': 'theme'},
    ],
    'usage': {
        'input_tokens': 120,
        'input_tokens_details': {'cache_write_tokens': 0, 'cached_tokens': 0},
        'output_tokens': 0,
        'output_tokens_details': {'reasoning_tokens': 0},
        'total_tokens': 120,
    },
}


async def test_decide_text_input_returns_raw_answers_with_refusals(openai_server):
    requests = openai_server(DECISION)

    answers = await llm.decide('Support never replied.', QUESTIONS)

    assert answers == [
        {'type': 'predicate', 'name': 'is_complaint', 'probability': 0.91},
        {'type': 'refusal', 'name': 'theme'},
    ]
    assert requests == [
        ('/v1/decisions', {'model': 'gpt-6-luna', 'input': 'Support never replied.', 'questions': QUESTIONS})
    ]


async def test_decide_dict_input_is_sent_as_json_in_a_user_message(openai_server):
    requests = openai_server(DECISION)

    await llm.decide({'cons': 'Support never replied.', 'rating': 2}, QUESTIONS)

    sent = requests[0][1]['input']
    assert sent == [
        {'role': 'user', 'content': [{'type': 'input_json', 'data': {'cons': 'Support never replied.', 'rating': 2}}]}
    ]


def test_client_is_built_once_with_the_key_from_the_environment(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'key-from-env')
    llm._client.cache_clear()
    try:
        client = llm._client()
        assert client.api_key == 'key-from-env'
        assert llm._client() is client
    finally:
        llm._client.cache_clear()
