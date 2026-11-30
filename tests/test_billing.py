from decimal import Decimal
from types import SimpleNamespace

import pytest
from apify import Actor
from crawlee import service_locator
from crawlee._service_locator import ServiceLocator

from actor_kit import billing


@pytest.mark.parametrize(('value', 'expected'), [('1', True), ('0', False), ('', False), (None, False)])
def test_is_paying_true_only_for_one(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv('APIFY_USER_IS_PAYING', raising=False)
    else:
        monkeypatch.setenv('APIFY_USER_IS_PAYING', value)

    assert billing.is_paying() is expected


@pytest.fixture
def fresh_sdk_globals(monkeypatch):
    """Give one Actor run fresh SDK globals, and restore the old ones after the test.

    The SDK keeps its configuration, storage client and current Actor in process-wide globals,
    which an Actor run sets once. The SDK has no public reset, so this patches the private fields.
    """
    for name in ('_configuration', '_event_manager', '_storage_client'):
        monkeypatch.setattr(service_locator, name, None)
    monkeypatch.setattr(ServiceLocator, 'global_storage_instance_manager', None)
    monkeypatch.setattr(Actor, '__wrapped__', Actor.__wrapped__)


@pytest.mark.anyio
@pytest.mark.usefixtures('fresh_sdk_globals')
async def test_charge_keeps_what_fits_and_never_charges_past_the_limit(monkeypatch, tmp_path):
    # A local run with the SDK's real charging manager. In its test mode every event costs $1 and
    # nothing is billed.
    monkeypatch.delenv('APIFY_IS_AT_HOME', raising=False)
    monkeypatch.setenv('CRAWLEE_STORAGE_DIR', str(tmp_path))
    monkeypatch.setenv('ACTOR_TEST_PAY_PER_EVENT', 'true')
    monkeypatch.setenv('ACTOR_MAX_TOTAL_CHARGE_USD', '3')

    async with Actor(exit_process=False, configure_logging=False):
        kept = [
            await billing.charge('review-analysed', 2),
            await billing.charge('review-analysed', 20),
            await billing.charge('review-analysed', 1),
        ]
        charged_usd = Actor.get_charging_manager().calculate_total_charged_amount()

    assert kept == [2, 1, 0]
    assert charged_usd == Decimal(3)


@pytest.mark.anyio
async def test_charge_without_a_maximum_keeps_all(monkeypatch):
    # Without pay-per-event pricing the SDK reports no maximum (None) and charges nothing.
    calls = []

    async def fake_charge(event_name, *, count):
        calls.append((event_name, count))

    manager = SimpleNamespace(calculate_max_event_charge_count_within_limit=lambda event_name: None)
    monkeypatch.setattr(Actor, 'get_charging_manager', lambda: manager)
    monkeypatch.setattr(Actor, 'charge', fake_charge)

    assert await billing.charge('review-analysed', 20) == 20
    assert calls == [('review-analysed', 20)]
