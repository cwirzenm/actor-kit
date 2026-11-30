"""Run other Apify Actors and return their dataset items."""

from collections.abc import Callable

from apify import Actor
from apify_client.errors import ApifyApiError


async def run(actor: str | list[str], run_input: dict | Callable[[str], dict]) -> list[dict]:
    """Return the dataset items of the first Actor run that succeeds with items.

    A list of Actor IDs is tried in order. A callable `run_input` builds the input for each ID.
    A run that does not succeed, an empty dataset or an API error moves on to the next ID.
    When every ID fails, `RuntimeError` names each ID and its reason.
    """
    actor_ids = [actor] if isinstance(actor, str) else actor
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
    """Run one Actor and return its items, or the reason it failed."""
    try:
        actor_run = await Actor.call(actor_id, actor_input)
        if actor_run.status != 'SUCCEEDED':
            return f'run {actor_run.id} ended {actor_run.status}'
        dataset = Actor.apify_client.dataset(actor_run.default_dataset_id)
        items = [item async for item in dataset.iterate_items()]
    except ApifyApiError as error:
        return f'API error: {error}'
    return items or f'run {actor_run.id} returned no items'
