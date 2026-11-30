from types import SimpleNamespace

import pytest
from apify import Actor

from actor_kit import billing


@pytest.mark.parametrize(('value', 'expected'), [('1', True), ('0', False), ('', False), (None, False)])
def test_is_paying_true_only_for_one(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv('APIFY_USER_IS_PAYING', raising=False)
    else:
        monkeypatch.setenv('APIFY_USER_IS_PAYING', value)

    assert billing.is_paying() is expected


@pytest.mark.anyio
@pytest.mark.parametrize(('charged', 'expected'), [(20, 20), (7, 7), (0, 0)], ids=['full', 'partial', 'none'])
async def test_charge_returns_the_events_charged(monkeypatch, charged, expected):
    calls = []

    async def fake_charge(event_name, *, count):
        calls.append((event_name, count))
        return SimpleNamespace(charged_count=charged, event_charge_limit_reached=charged < count)

    monkeypatch.setattr(Actor, 'charge', fake_charge)

    assert await billing.charge('review-analysed', 20) == expected
    assert calls == [('review-analysed', 20)]
