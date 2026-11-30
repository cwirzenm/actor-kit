from types import SimpleNamespace

import pytest
from apify import Actor
from apify_client.errors import ApifyApiError

from actor_kit import actors

pytestmark = pytest.mark.anyio

ITEMS = [{'review': 'Fast setup'}, {'review': 'Slow support'}]


def not_found() -> ApifyApiError:
    body = {'error': {'type': 'record-not-found', 'message': 'Actor was not found'}}
    response = SimpleNamespace(status_code=404, text='not found', json=lambda: body)
    return ApifyApiError(response, 1)


def succeeded(run_id: str, dataset_id: str) -> SimpleNamespace:
    return SimpleNamespace(id=run_id, status='SUCCEEDED', default_dataset_id=dataset_id)


class FakeApify:
    """Stands in for `Actor.call` and the dataset client that `run` reads items from."""

    def __init__(self, outcomes: dict, datasets: dict):
        self.outcomes = outcomes  # Actor ID -> a run, or an exception to raise
        self.datasets = datasets  # dataset ID -> items
        self.calls = []

    async def call(self, actor_id, run_input):
        self.calls.append((actor_id, run_input))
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


@pytest.fixture
def fake_apify(monkeypatch):
    def install(outcomes: dict, datasets: dict) -> FakeApify:
        fake = FakeApify(outcomes, datasets)
        monkeypatch.setattr(Actor, 'call', fake.call)
        monkeypatch.setattr(Actor, '_apify_client', fake)
        return fake

    return install


async def test_run_one_actor_returns_its_items_and_passes_the_input(fake_apify):
    fake = fake_apify({'a/scraper': succeeded('r1', 'd1')}, {'d1': ITEMS})

    items = await actors.run('a/scraper', {'startUrls': ['https://example.com'], 'max': 5})

    assert items == ITEMS
    assert fake.calls == [('a/scraper', {'startUrls': ['https://example.com'], 'max': 5})]


@pytest.mark.parametrize(
    ('first_outcome', 'first_datasets'),
    [
        (SimpleNamespace(id='r1', status='FAILED', default_dataset_id='d1'), {'d1': ITEMS}),
        (succeeded('r1', 'd1'), {'d1': []}),
        (not_found(), {}),
    ],
    ids=['run-failed', 'empty-dataset', 'api-error'],
)
async def test_run_failure_moves_to_the_next_actor(fake_apify, first_outcome, first_datasets):
    fake = fake_apify(
        {'a/first': first_outcome, 'b/second': succeeded('r2', 'd2')},
        {**first_datasets, 'd2': ITEMS},
    )

    items = await actors.run(['a/first', 'b/second'], {'max': 5})

    assert items == ITEMS
    assert [actor_id for actor_id, _ in fake.calls] == ['a/first', 'b/second']


async def test_run_first_success_does_not_start_the_fallback(fake_apify):
    fake = fake_apify(
        {'a/first': succeeded('r1', 'd1'), 'b/second': succeeded('r2', 'd2')},
        {'d1': ITEMS, 'd2': [{'review': 'other'}]},
    )

    items = await actors.run(['a/first', 'b/second'], {'max': 5})

    assert items == ITEMS
    assert [actor_id for actor_id, _ in fake.calls] == ['a/first']


async def test_run_callable_input_builds_one_input_per_actor(fake_apify):
    fake = fake_apify(
        {'a/first': succeeded('r1', 'd1'), 'b/second': succeeded('r2', 'd2')},
        {'d1': [], 'd2': ITEMS},
    )

    await actors.run(['a/first', 'b/second'], lambda actor_id: {'source': actor_id})

    assert fake.calls == [('a/first', {'source': 'a/first'}), ('b/second', {'source': 'b/second'})]


async def test_run_every_actor_fails_raises_with_each_reason(fake_apify):
    fake_apify(
        {
            'a/first': SimpleNamespace(id='r1', status='TIMED-OUT', default_dataset_id='d1'),
            'b/second': succeeded('r2', 'd2'),
            'c/third': not_found(),
        },
        {'d1': ITEMS, 'd2': []},
    )

    with pytest.raises(RuntimeError) as raised:
        await actors.run(['a/first', 'b/second', 'c/third'], {'max': 5})

    assert str(raised.value) == (
        'Every Actor failed. a/first: run r1 ended TIMED-OUT; b/second: run r2 returned no items; '
        'c/third: API error: Actor was not found'
    )


async def test_run_other_error_propagates_without_trying_the_fallback(fake_apify):
    fake = fake_apify({'a/first': ValueError('bad input'), 'b/second': succeeded('r2', 'd2')}, {'d2': ITEMS})

    with pytest.raises(ValueError, match='^bad input$'):
        await actors.run(['a/first', 'b/second'], {'max': 5})

    assert [actor_id for actor_id, _ in fake.calls] == ['a/first']
