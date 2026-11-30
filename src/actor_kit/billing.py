"""Charge pay-per-event events, and tell paying users from free ones."""

import os

from apify import Actor


def is_paying() -> bool:
    """Return whether the user running the Actor is on a paying plan."""
    return os.environ.get('APIFY_USER_IS_PAYING') == '1'


async def charge(event: str, count: int = 1) -> int:
    """Charge `count` events and return how many were charged.

    Fewer than `count` means the user's maximum charge is reached, and the caller stops.
    """
    result = await Actor.charge(event, count=count)
    return result.charged_count
