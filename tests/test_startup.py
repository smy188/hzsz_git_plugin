"""Regression test for loading saved entries without GitPython."""

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from homeassistant import bootstrap, loader
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant

DOMAIN = "hzsz_git_plugin"


def saved_entry(entry_id: str, title: str, branch: str) -> dict:
    """Build an already installed entry as stored by Home Assistant."""
    return {
        "entry_id": entry_id,
        "domain": DOMAIN,
        "title": title,
        "source": "user",
        "version": 1,
        "minor_version": 1,
        "unique_id": None,
        "disabled_by": None,
        "discovery_keys": {},
        "pref_disable_new_entities": False,
        "pref_disable_polling": False,
        "created_at": "2026-01-01T00:00:00+00:00",
        "modified_at": "2026-01-01T00:00:00+00:00",
        "subentries": [],
        "options": {},
        "data": {
            "repo_url": "https://example.invalid/repo.git",
            "branch": branch,
            "_installed": True,
        },
    }


class StartupTest(IsolatedAsyncioTestCase):
    async def test_existing_entries_load_without_gitpython(self):
        components = Path(__file__).resolve().parents[1] / "custom_components"
        with TemporaryDirectory() as temp:
            config_dir = Path(temp)
            shutil.copytree(components, config_dir / "custom_components")
            storage = config_dir / ".storage"
            storage.mkdir()
            stored_entries = {
                "version": 1,
                "minor_version": 5,
                "key": "core.config_entries",
                "data": {
                    "entries": [
                        saved_entry("0" * 32, "plugins", "main"),
                        saved_entry("1" * 32, "default_components", "master"),
                    ],
                },
            }
            (storage / "core.config_entries").write_text(
                json.dumps(stored_entries), encoding="utf-8"
            )
            hass = HomeAssistant(temp)
            loader.async_setup(hass)
            hass.config.skip_pip = True
            try:
                with (
                    patch.object(bootstrap, "DEFAULT_INTEGRATIONS", set()),
                    patch.object(sys, "path", [temp, *sys.path]),
                    patch.dict(sys.modules, {"git": None}),
                ):
                    await bootstrap.async_from_config_dict({}, hass)
                    states = {
                        entry.title: entry.state
                        for entry in hass.config_entries.async_entries(DOMAIN)
                    }
                    self.assertEqual(
                        states,
                        {
                            "plugins": ConfigEntryState.LOADED,
                            "default_components": ConfigEntryState.LOADED,
                        },
                    )
                    self.assertTrue(hass.services.has_service(DOMAIN, "install"))
                    module = sys.modules[f"custom_components.{DOMAIN}"]
                    self.assertEqual(
                        Path(module.__file__).parent,
                        config_dir / "custom_components" / DOMAIN,
                    )
                    result = await hass.config_entries.flow.async_init(
                        DOMAIN, context={"source": "user"}
                    )
                    self.assertEqual(result["step_id"], "user")
            finally:
                await hass.async_stop(force=True)
