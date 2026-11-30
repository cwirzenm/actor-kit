"""Run other Apify Actors and return their dataset items."""

from apify import Actor


async def run(actor_id: str, run_input: dict) -> list[dict]:
    """Run an Actor and return its dataset items.

    The run's timeout is this run's remaining time, so it cannot outlive this run. A run that
    ends early returns the items it saved, because they are already paid for; with no items it
    raises `RuntimeError`. API errors propagate.
    """
    actor_run = await Actor.call(actor_id, run_input, timeout='inherit')
    dataset = Actor.apify_client.dataset(actor_run.default_dataset_id)
    items = [item async for item in dataset.iterate_items()]
    if actor_run.status != 'SUCCEEDED':
        if not items:
            raise RuntimeError(f'{actor_id} run {actor_run.id} ended {actor_run.status} with no items')
        Actor.log.warning(f'{actor_id} run {actor_run.id} ended {actor_run.status}; keeping its {len(items)} items')
    return items
