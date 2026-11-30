from types import SimpleNamespace

import pytest
from apify import Actor
from apify_client.errors import ApifyApiError

from actor_kit import actors

pytestmark = pytest.mark.anyio

ITEMS = [{'review': 'Fast setup'}, {'review': 'Slow support'}]


def not_found(actor_id: str) -> ApifyApiError:
    """Return the error the client raises when it starts an Actor that does not exist."""
    body = {'error': {'type': 'record-not-found', 'message': 'Actor with this name was not found'}}
    response = SimpleNamespace(status_code=404, text='not found', json=lambda: body)
    url = f'https://api.apify.com/v2/actors/{actor_id.replace("/", "~")}/runs'
    return ApifyApiError(response, 1, method='POST', url=url)


def ended(status: str, run_id: str, dataset_id: str) -> SimpleNamespace:
    return SimpleNamespace(id=run_id, status=status, default_dataset_id=dataset_id)


class FakeApify:
    """Stands in for `Actor.call` and the dataset client that `run` reads items from."""

    def __init__(self, outcomes: dict, datasets: dict):
        self.outcomes = outcomes  # Actor ID -> a run, or an exception to raise
        self.datasets = datasets  # dataset ID -> items
        self.calls = []

    async def call(self, actor_id, run_input, *, timeout):
        self.calls.append((actor_id, run_input, timeout))
        outcome = self.outcomes[actor_id]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def dataset(self, dataset_id):
        items = self.datasets[dataset_id]

        async def iterate_items():
            for item in items:
                yield item

        return SimpleNamespace(iterate_items=iterate_items)

    def actor_ids(self) -> list[str]:
        return [actor_id for actor_id, _, _ in self.calls]


@pytest.fixture
def fake_apify(monkeypatch):
    def install(outcomes: dict, datasets: dict) -> FakeApify:
        fake = FakeApify(outcomes, datasets)
        monkeypatch.setattr(Actor, 'call', fake.call)
        monkeypatch.setattr(Actor, '_apify_client', fake)
        return fake

    return install


async def test_run_one_actor_returns_its_items_and_passes_the_input(fake_apify):
    fake = fake_apify({'a/scraper': ended('SUCCEEDED', 'r1', 'd1')}, {'d1': ITEMS})

    items = await actors.run('a/scraper', {'startUrls': ['https://example.com'], 'max': 5})

    assert items == ITEMS
    assert fake.calls == [('a/scraper', {'startUrls': ['https://example.com'], 'max': 5}, 'inherit')]


@pytest.mark.parametrize(
    ('first_outcome', 'first_datasets'),
    [
        (ended('FAILED', 'r1', 'd1'), {'d1': []}),
        (ended('SUCCEEDED', 'r1', 'd1'), {'d1': []}),
        (not_found('a/first'), {}),
    ],
    ids=['run-failed', 'empty-dataset', 'api-error'],
)
async def test_run_failure_moves_to_the_next_actor(fake_apify, first_outcome, first_datasets):
    fake = fake_apify(
        {'a/first': first_outcome, 'b/second': ended('SUCCEEDED', 'r2', 'd2')},
        {**first_datasets, 'd2': ITEMS},
    )

    items = await actors.run(['a/first', 'b/second'], {'max': 5})

    assert items == ITEMS
    assert fake.actor_ids() == ['a/first', 'b/second']


@pytest.mark.parametrize('status', ['SUCCEEDED', 'TIMED-OUT', 'FAILED', 'ABORTED'])
async def test_run_items_stop_the_fallback_whatever_the_status(fake_apify, status):
    fake = fake_apify(
        {'a/first': ended(status, 'r1', 'd1'), 'b/second': ended('SUCCEEDED', 'r2', 'd2')},
        {'d1': ITEMS, 'd2': [{'review': 'other'}]},
    )

    items = await actors.run(['a/first', 'b/second'], {'max': 5})

    assert items == ITEMS
    assert fake.actor_ids() == ['a/first']


async def test_run_callable_input_builds_one_input_per_actor(fake_apify):
    fake = fake_apify(
        {'a/first': ended('SUCCEEDED', 'r1', 'd1'), 'b/second': ended('SUCCEEDED', 'r2', 'd2')},
        {'d1': [], 'd2': ITEMS},
    )

    await actors.run(['a/first', 'b/second'], lambda actor_id: {'source': actor_id})

    assert fake.calls == [
        ('a/first', {'source': 'a/first'}, 'inherit'),
        ('b/second', {'source': 'b/second'}, 'inherit'),
    ]


async def test_run_every_actor_fails_raises_with_each_reason(fake_apify):
    fake_apify(
        {
            'a/first': ended('TIMED-OUT', 'r1', 'd1'),
            'b/second': ended('SUCCEEDED', 'r2', 'd2'),
            'c/third': not_found('c/third'),
        },
        {'d1': [], 'd2': []},
    )

    with pytest.raises(RuntimeError) as raised:
        await actors.run(['a/first', 'b/second', 'c/third'], {'max': 5})

    assert str(raised.value) == (
        'Every Actor failed. a/first: run r1 ended TIMED-OUT with no items; '
        'b/second: run r2 ended SUCCEEDED with no items; '
        'c/third: API error: POST /v2/actors/c~third/runs: Actor with this name was not found'
    )


async def test_run_no_actor_ids_raises():
    with pytest.raises(ValueError, match='^No Actor IDs given$'):
        await actors.run([], {'max': 5})


async def test_run_other_error_propagates_without_trying_the_fallback(fake_apify):
    fake = fake_apify(
        {'a/first': ValueError('bad input'), 'b/second': ended('SUCCEEDED', 'r2', 'd2')},
        {'d2': ITEMS},
    )

    with pytest.raises(ValueError, match='^bad input$'):
        await actors.run(['a/first', 'b/second'], {'max': 5})

    assert fake.actor_ids() == ['a/first']
