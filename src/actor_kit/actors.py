"""Run other Apify Actors and return their dataset items."""

from collections.abc import Callable

from apify import Actor
from apify_client.errors import ApifyApiError


async def run(actor: str | list[str], run_input: dict | Callable[[str], dict]) -> list[dict]:
    """Return the dataset items of the first Actor run that has items.

    A list of Actor IDs is tried in order. A callable `run_input` builds the input for each ID.
    A run with no items or an API error moves on to the next ID. A run that ends early with
    items returns them, because they are already paid for. When every ID fails,
    `RuntimeError` names each ID and its reason.
    """
    actor_ids = [actor] if isinstance(actor, str) else actor
    if not actor_ids:
        raise ValueError('No Actor IDs given')
    failures = []
    for actor_id in actor_ids:
        actor_input = run_input(actor_id) if callable(run_input) else run_input
        result = await _attempt(actor_id, actor_input)
        if isinstance(result, list):
            return result
        Actor.log.warning(f'{actor_id} failed: {result}')
        failures.append(f'{actor_id}: {result}')
    raise RuntimeError(f'Every Actor failed. {"; ".join(failures)}')


async def _attempt(actor_id: str, actor_input: dict) -> list[dict] | str:
    """Run one Actor and return its items, or the reason it failed.

    The run's timeout is this run's remaining time, so it cannot outlive this run.
    """
    try:
        actor_run = await Actor.call(actor_id, actor_input, timeout='inherit')
        dataset = Actor.apify_client.dataset(actor_run.default_dataset_id)
        items = [item async for item in dataset.iterate_items()]
    except ApifyApiError as error:
        return f'API error: {error}'
    if not items:
        return f'run {actor_run.id} ended {actor_run.status} with no items'
    if actor_run.status != 'SUCCEEDED':
        Actor.log.warning(f'{actor_id} run {actor_run.id} ended {actor_run.status}; keeping its {len(items)} items')
    return items
