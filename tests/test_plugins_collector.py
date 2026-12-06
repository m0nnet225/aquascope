"""Unit tests for external collector discovery in aquascope.plugins.

Entry points are mocked so these tests do not require installed third-party
plugins or network access. Metadata validation and registry integration are
covered separately by registry tests.
"""

import logging
from unittest.mock import MagicMock

import pytest

from aquascope import plugins


class TestPluginDiscovery:
    """Verify that discovery loads valid plugins and skips broken ones."""

    @staticmethod
    def make_entry_point(name, provider=None, error=None):
        """Create a fake installed entry point with a controlled load() result."""
        ep = MagicMock()
        ep.name = name
        if error is not None:
            # Simulate a failure while importing or loading an external plugin.
            ep.load.side_effect = error
        else:
            ep.load.return_value = provider
        return ep

    @staticmethod
    def mock_entry_points(monkeypatch, entries):
        """Replace package discovery without modifying the Python environment."""
        def fake_entry_points(*, group):
            # Verify that discovery searches the documented entry-point group.
            assert group == "aquascope.collectors"
            return entries

        monkeypatch.setattr(plugins, "entry_points", fake_entry_points)

    def test_no_plugins(self, monkeypatch):
        """An environment with no plugins should produce an empty mapping."""
        self.mock_entry_points(monkeypatch, [])

        result = plugins.discover_collectors()

        assert result == {}

    def test_discovers_one_valid_plugin(self, monkeypatch):
        """A valid entry point should expose its collector and metadata."""
        class FakeCollector:
            pass

        metadata = {
            "key": "cote_d_ivoire_water",
            "label": "cote_d_ivoire Water",
            "region": "cote_d_ivoire",
            "description": "Hydrological observations from cote_d_ivoire",
        }
        ep = self.make_entry_point(
            "cote_d_ivoire_water",
            {"collector": FakeCollector, "metadata": metadata},
        )
        self.mock_entry_points(monkeypatch, [ep])

        result = plugins.discover_collectors()

        assert set(result) == {"cote_d_ivoire_water"}
        assert result["cote_d_ivoire_water"]["collector"] is FakeCollector
        assert result["cote_d_ivoire_water"]["metadata"] is metadata
        ep.load.assert_called_once_with()

    def test_discovers_multiple_valid_plugins(self, monkeypatch):
        """All valid entry points should be included in the result."""
        class cote_d_ivoireCollector:
            pass

        class BrazilCollector:
            pass

        cote_d_ivoire_metadata = {"key": "cote_d_ivoire_water", "label": "cote_d_ivoire Water"}
        brazil_metadata = {"key": "brazil_water", "label": "Brazil Water"}
        cote_d_ivoire_ep = self.make_entry_point(
            "cote_d_ivoire_water",
            {"collector": cote_d_ivoireCollector, "metadata": cote_d_ivoire_metadata},
        )
        brazil_ep = self.make_entry_point(
            "brazil_water",
            {"collector": BrazilCollector, "metadata": brazil_metadata},
        )
        self.mock_entry_points(monkeypatch, [cote_d_ivoire_ep, brazil_ep])

        result = plugins.discover_collectors()

        assert set(result) == {"cote_d_ivoire_water", "brazil_water"}
        assert result["cote_d_ivoire_water"]["collector"] is cote_d_ivoireCollector
        assert result["brazil_water"]["collector"] is BrazilCollector
        cote_d_ivoire_ep.load.assert_called_once_with()
        brazil_ep.load.assert_called_once_with()

    def test_skips_plugin_when_loading_raises(self, monkeypatch, caplog):
        """A plugin that fails to load should be skipped and logged."""
        broken_ep = self.make_entry_point(
            "broken_water", error=ImportError("Missing plugin dependency")
        )
        self.mock_entry_points(monkeypatch, [broken_ep])

        # caplog captures warnings without requiring a logging configuration.
        with caplog.at_level(logging.WARNING, logger=plugins.__name__):
            result = plugins.discover_collectors()

        assert result == {}
        assert "Skipping broken plugin 'broken_water'" in caplog.text
        broken_ep.load.assert_called_once_with()

    @pytest.mark.parametrize("missing_field", ["collector", "metadata"])
    def test_skips_plugin_missing_required_field(
        self, monkeypatch, caplog, missing_field
    ):
        """A provider missing either required key should be skipped."""
        provider = {
            "collector": object,
            "metadata": {"key": "incomplete_water"},
        }
        del provider[missing_field]
        ep = self.make_entry_point("incomplete_water", provider)
        self.mock_entry_points(monkeypatch, [ep])

        with caplog.at_level(logging.WARNING, logger=plugins.__name__):
            result = plugins.discover_collectors()

        assert result == {}
        assert "Skipping broken plugin 'incomplete_water'" in caplog.text

    def test_broken_plugin_does_not_block_other_plugins(
        self, monkeypatch, caplog
    ):
        """Discovery should continue after a broken entry point."""
        class FirstCollector:
            pass

        class SecondCollector:
            pass

        first_ep = self.make_entry_point(
            "first_water",
            {"collector": FirstCollector, "metadata": {"key": "first_water"}},
        )
        broken_ep = self.make_entry_point(
            "broken_water", error=RuntimeError("Plugin initialization failed")
        )
        second_ep = self.make_entry_point(
            "second_water",
            {"collector": SecondCollector, "metadata": {"key": "second_water"}},
        )
        self.mock_entry_points(monkeypatch, [first_ep, broken_ep, second_ep])

        with caplog.at_level(logging.WARNING, logger=plugins.__name__):
            result = plugins.discover_collectors()

        assert set(result) == {"first_water", "second_water"}
        assert result["first_water"]["collector"] is FirstCollector
        assert result["second_water"]["collector"] is SecondCollector
        assert "Skipping broken plugin 'broken_water'" in caplog.text
        first_ep.load.assert_called_once_with()
        broken_ep.load.assert_called_once_with()
        second_ep.load.assert_called_once_with()
