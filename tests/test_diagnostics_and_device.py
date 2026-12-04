"""Diagnostics leave out private content; the device follows the Mac's name."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient

from custom_components.mac_sync import safe_name
from custom_components.mac_sync.const import DOMAIN
from custom_components.mac_sync.diagnostics import async_get_config_entry_diagnostics
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .test_quiet_updates import TRIP, WORK, _push, _upload, client  # noqa: F401


async def test_diagnostics_have_counts_not_contents(
    hass: HomeAssistant,
    client: TestClient,  # noqa: F811
) -> None:
    await _push(hass, client, calendars=[WORK], albums=[TRIP])
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["sections"]["calendars"] == 1
    assert diagnostics["albums"] == [{"files": 2, "synced": 0, "kind": "My Albums"}]
    text = json.dumps(diagnostics)
    for private in ("Work", "Trip", "a_1.jpg", "Test Mac", "iCloud"):
        assert private not in text


async def test_device_follows_the_macs_name(
    hass: HomeAssistant,
    client: TestClient,  # noqa: F811
) -> None:
    await _push(hass, client, calendars=[WORK])
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
    registry = dr.async_get(hass)
    (device,) = dr.async_entries_for_config_entry(registry, entry.entry_id)
    assert device.name == "Test Mac"

    resp = await client.post(
        "/api/mac_sync/push", json={"source": "Studio Mac", "calendars": [WORK]}
    )
    assert resp.status == 200
    await hass.async_block_till_done()
    (device,) = dr.async_entries_for_config_entry(registry, entry.entry_id)
    assert device.name == "Studio Mac"


async def test_uploads_dont_clean_every_name_each_time(
    hass: HomeAssistant,
    client: TestClient,  # noqa: F811
    tmp_path: Path,
) -> None:
    """A big album's file names are cleaned once, not once per uploaded photo."""
    files = [f"p_{n}.jpg" for n in range(200)]
    await _push(hass, client, albums=[{**TRIP, "files": files, "count": 200}])
    with patch("custom_components.mac_sync.safe_name", wraps=safe_name) as cleaned:
        for name in files[:5]:
            await _upload(hass, client, "trip", name)
    # Each upload cleans its album and file name; the album's list once.
    assert cleaned.call_count <= len(files) + 2 * 5
