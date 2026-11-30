"""Charge pay-per-event events, and tell paying users from free ones."""

import os

from apify import Actor


def is_paying() -> bool:
    """Return whether the user running the Actor is on a paying plan."""
    return os.environ.get('APIFY_USER_IS_PAYING') == '1'


async def charge(event: str, count: int = 1) -> int:
    """Charge up to `count` events and return how many the user may keep.

    It charges only the events that fit under the user's maximum charge. Asked for more, the SDK
    would charge one event past the maximum so that the platform aborts the run. Fewer than
    `count` means the maximum is reached, and the caller stops. A run that does not use
    pay-per-event pricing, such as a local run, has no maximum, charges nothing and keeps all.

    Call it from one task at a time. It reads what fits before the SDK takes its charge lock, so
    a concurrent charge or `Actor.push_data` can spend the room in between.
    """
    fits = Actor.get_charging_manager().calculate_max_event_charge_count_within_limit(event)
    keep = count if fits is None else min(count, fits)
    await Actor.charge(event, count=keep)
    return keep
