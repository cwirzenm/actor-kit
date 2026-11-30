from types import SimpleNamespace

import pytest
from apify import Actor
from apify_client.errors import ApifyApiError

from actor_kit import actors

pytestmark = pytest.mark.anyio

ITEMS = [{'review': 'Fast setup'}, {'review': 'Slow support'}]
INPUT = {'startUrls': ['https://example.com'], 'max': 5}


def not_found(actor_id: str) -> ApifyApiError:
    """Return the error the client raises when it starts an Actor that does not exist."""
    body = {'error': {'type': 'record-not-found', 'message': 'Actor with this name was not found'}}
    response = SimpleNamespace(status_code=404, text='not found', json=lambda: body)
    url = f'https://api.apify.com/v2/actors/{actor_id.replace("/", "~")}/runs'
    return ApifyApiError(response, 1, method='POST', url=url)


@pytest.fixture
def fake_apify(monkeypatch):
    """Replace `Actor.call` and the dataset client with one canned outcome.

    The outcome is a run status whose dataset holds `items`, or an exception `Actor.call` raises.
    """

    def install(outcome, items=()):
        calls = []

        async def call(actor_id, run_input, *, timeout):
            calls.append((actor_id, run_input, timeout))
            if isinstance(outcome, Exception):
                raise outcome
            return SimpleNamespace(id='r1', status=outcome, default_dataset_id='d1')

        async def iterate_items():
            for item in items:
                yield item

        client = SimpleNamespace(dataset=lambda dataset_id: SimpleNamespace(iterate_items=iterate_items))
        monkeypatch.setattr(Actor, 'call', call)
        monkeypatch.setattr(Actor, '_apify_client', client)
        return calls

    return install


async def test_run_returns_the_items_and_passes_the_input_with_the_inherited_timeout(fake_apify):
    calls = fake_apify('SUCCEEDED', ITEMS)

    assert await actors.run('a/scraper', INPUT) == ITEMS
    assert calls == [('a/scraper', INPUT, 'inherit')]


async def test_run_succeeded_with_no_items_returns_an_empty_list(fake_apify):
    fake_apify('SUCCEEDED')

    assert await actors.run('a/scraper', INPUT) == []


EARLY_ENDS = ['TIMED-OUT', 'FAILED', 'ABORTED']


@pytest.mark.parametrize('status', EARLY_ENDS)
async def test_run_ended_early_keeps_its_items_and_warns(fake_apify, caplog, status):
    fake_apify(status, ITEMS)

    assert await actors.run('a/scraper', INPUT) == ITEMS
    assert [r.getMessage() for r in caplog.records if r.levelname == 'WARNING'] == [
        f'a/scraper run r1 ended {status}; keeping its 2 items'
    ]


@pytest.mark.parametrize('status', EARLY_ENDS)
async def test_run_ended_early_with_no_items_raises(fake_apify, status):
    fake_apify(status)

    with pytest.raises(RuntimeError, match=f'^a/scraper run r1 ended {status} with no items$'):
        await actors.run('a/scraper', INPUT)


async def test_run_api_error_propagates(fake_apify):
    fake_apify(not_found('a/scraper'))

    with pytest.raises(ApifyApiError, match='^POST /v2/actors/a~scraper/runs: Actor with this name was not found$'):
        await actors.run('a/scraper', INPUT)
