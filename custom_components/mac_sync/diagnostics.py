"""Diagnostics for Mac Sync: what was synced, without its contents."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from . import VERSION, MacSyncStore
from .const import SECTION_ALBUMS, SECTIONS


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Counts per section and album, never titles, events, notes or file names.

    Calendars, reminders, notes and photos are private, and diagnostics end up
    attached to public issues.
    """
    store: MacSyncStore = entry.runtime_data
    data = store.data
    sections = {section: len(data.get(section) or {}) for section in SECTIONS}
    albums = [
        {
            "files": len(album.get("files") or []),
            "synced": album.get("synced"),
            "kind": album.get("kind"),
        }
        for album in (data.get(SECTION_ALBUMS) or {}).values()
    ]
    return {
        "version": VERSION,
        "last_sync": data.get("last_sync"),
        "has_source": bool(data.get("source")),
        "sections": sections,
        "albums": albums,
    }
