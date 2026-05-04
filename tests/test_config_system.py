"""Interactive config system tests.

Tests for config option parsing, selector parsing, config item building,
finalization, TOML writer extensions, deep merge, and persistence round-trip.

Run: ``python3 -m unittest discover tests``
"""

from __future__ import annotations

import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "ms-s1-max-setup"
sys.path.insert(0, str(ROOT))

from lib.services import (  # noqa: E402
    ConfigOption,
    ServiceTemplate,
    _ConfigItem,
    _build_config_items,
    _finalize_config,
    _parse_config_option,
    _parse_selector,
)
from lib.config import (  # noqa: E402
    _deep_merge,
    _write_toml,
    default_config,
    load_service_config,
    save_config,
    save_service_config,
)


# ---------------------------------------------------------------------------
# _parse_config_option
# ---------------------------------------------------------------------------

class ParseConfigOptionTests(unittest.TestCase):
    TEMPLATE_PATH = Path("test-template.toml")

    def test_valid_text_option(self):
        raw = {"key": "hostname", "label": "Hostname", "type": "text", "default": "localhost"}
        opt = _parse_config_option(raw, self.TEMPLATE_PATH)
        self.assertEqual(opt.key, "hostname")
        self.assertEqual(opt.label, "Hostname")
        self.assertEqual(opt.type, "text")
        self.assertEqual(opt.default, "localhost")

    def test_valid_port_option(self):
        raw = {"key": "api_port", "label": "API port", "type": "port", "default": 5000}
        opt = _parse_config_option(raw, self.TEMPLATE_PATH)
        self.assertEqual(opt.type, "port")
        self.assertEqual(opt.default, 5000)

    def test_valid_bool_option(self):
        raw = {
            "key": "signup", "label": "Allow signup", "type": "bool",
            "default": True, "true_value": "true", "false_value": "false",
        }
        opt = _parse_config_option(raw, self.TEMPLATE_PATH)
        self.assertTrue(opt.default)
        self.assertEqual(opt.true_value, "true")
        self.assertEqual(opt.false_value, "false")

    def test_valid_choice_option(self):
        raw = {
            "key": "role", "label": "Default role", "type": "choice",
            "default": "user", "choices": ["pending", "user", "admin"],
        }
        opt = _parse_config_option(raw, self.TEMPLATE_PATH)
        self.assertEqual(opt.choices, ["pending", "user", "admin"])
        self.assertEqual(opt.default, "user")

    def test_missing_required_field_raises(self):
        for missing in ("key", "label", "type", "default"):
            raw = {"key": "k", "label": "L", "type": "text", "default": "x"}
            del raw[missing]
            with self.assertRaises(KeyError):
                _parse_config_option(raw, self.TEMPLATE_PATH)

    def test_invalid_type_raises(self):
        raw = {"key": "k", "label": "L", "type": "color", "default": "red"}
        with self.assertRaises(ValueError):
            _parse_config_option(raw, self.TEMPLATE_PATH)

    def test_choice_without_choices_raises(self):
        raw = {"key": "k", "label": "L", "type": "choice", "default": "a"}
        with self.assertRaises(ValueError):
            _parse_config_option(raw, self.TEMPLATE_PATH)

    def test_bool_defaults(self):
        raw = {"key": "k", "label": "L", "type": "bool", "default": False}
        opt = _parse_config_option(raw, self.TEMPLATE_PATH)
        self.assertEqual(opt.true_value, "True")
        self.assertEqual(opt.false_value, "False")


# ---------------------------------------------------------------------------
# _parse_selector
# ---------------------------------------------------------------------------

class ParseSelectorTests(unittest.TestCase):

    def test_single_digit(self):
        self.assertEqual(_parse_selector("1", 5), [0])

    def test_multiple_digits(self):
        self.assertEqual(_parse_selector("135", 5), [0, 2, 4])

    def test_deduplication(self):
        self.assertEqual(_parse_selector("331", 5), [0, 2])

    def test_sorted_output(self):
        self.assertEqual(_parse_selector("531", 5), [0, 2, 4])

    def test_empty_returns_none(self):
        self.assertIsNone(_parse_selector("", 5))

    def test_non_digit_returns_none(self):
        self.assertIsNone(_parse_selector("abc", 5))

    def test_mixed_letters_digits_returns_none(self):
        self.assertIsNone(_parse_selector("1a3", 5))

    def test_overflow_returns_none(self):
        self.assertIsNone(_parse_selector("6", 5))

    def test_zero_returns_none(self):
        self.assertIsNone(_parse_selector("0", 5))

    def test_all_valid_at_boundary(self):
        self.assertEqual(_parse_selector("5", 5), [4])


# ---------------------------------------------------------------------------
# _build_config_items
# ---------------------------------------------------------------------------

class BuildConfigItemsTests(unittest.TestCase):

    def _make_svc(self, *, default_port=None, config_options=None):
        return ServiceTemplate(
            name="test-svc",
            display_name="Test",
            category="Test",
            description="Test service",
            install_method="docker-compose",
            default_port=default_port,
            config_options=config_options or [],
        )

    def _make_cfg(self, *, ports=None, service_config=None):
        cfg = default_config()
        if ports:
            cfg["ports"] = ports
        if service_config:
            cfg["service_config"] = service_config
        return cfg

    def test_port_is_first_item(self):
        svc = self._make_svc(default_port=8080)
        items = _build_config_items(svc, self._make_cfg())
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].key, "port")
        self.assertEqual(items[0].index, 1)
        self.assertEqual(items[0].value, 8080)

    def test_no_port_no_options_empty(self):
        svc = self._make_svc()
        items = _build_config_items(svc, self._make_cfg())
        self.assertEqual(len(items), 0)

    def test_port_override_from_config(self):
        svc = self._make_svc(default_port=8080)
        cfg = self._make_cfg(ports={"test-svc": 9090})
        items = _build_config_items(svc, cfg)
        self.assertEqual(items[0].value, 9090)

    def test_config_options_follow_port(self):
        opts = [ConfigOption(key="api_port", label="API port", type="port", default=5000)]
        svc = self._make_svc(default_port=8080, config_options=opts)
        items = _build_config_items(svc, self._make_cfg())
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].key, "port")
        self.assertEqual(items[0].index, 1)
        self.assertEqual(items[1].key, "api_port")
        self.assertEqual(items[1].index, 2)
        self.assertEqual(items[1].value, 5000)

    def test_saved_config_overrides_default(self):
        opts = [ConfigOption(key="hostname", label="Hostname", type="text", default="localhost")]
        svc = self._make_svc(config_options=opts)
        cfg = self._make_cfg(service_config={"test-svc": {"hostname": "myhost"}})
        items = _build_config_items(svc, cfg)
        self.assertEqual(items[0].value, "myhost")

    def test_bool_string_coercion(self):
        opts = [ConfigOption(key="flag", label="Flag", type="bool", default=True)]
        svc = self._make_svc(config_options=opts)
        cfg = self._make_cfg(service_config={"test-svc": {"flag": "false"}})
        items = _build_config_items(svc, cfg)
        self.assertFalse(items[0].value)

    def test_bool_string_coercion_true(self):
        opts = [ConfigOption(key="flag", label="Flag", type="bool", default=False)]
        svc = self._make_svc(config_options=opts)
        cfg = self._make_cfg(service_config={"test-svc": {"flag": "yes"}})
        items = _build_config_items(svc, cfg)
        self.assertTrue(items[0].value)

    def test_options_without_port(self):
        opts = [ConfigOption(key="hostname", label="Hostname", type="text", default="__auto__")]
        svc = self._make_svc(config_options=opts)
        items = _build_config_items(svc, self._make_cfg())
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].index, 1)
        self.assertNotEqual(items[0].value, "__auto__")


# ---------------------------------------------------------------------------
# _finalize_config
# ---------------------------------------------------------------------------

class FinalizeConfigTests(unittest.TestCase):

    def test_port_extracted(self):
        items = [
            _ConfigItem(index=1, label="Port", key="port", type="port", value=9090, option=None),
        ]
        svc = ServiceTemplate(
            name="t", display_name="T", category="C", description="D",
            install_method="docker-compose",
        )
        result = _finalize_config(items, svc)
        self.assertEqual(result["port"], 9090)
        self.assertEqual(result["config_values"], {})
        self.assertEqual(result["config_rendered"], {})

    def test_config_values_collected(self):
        opt = ConfigOption(key="hostname", label="Hostname", type="text", default="localhost")
        items = [
            _ConfigItem(index=1, label="Port", key="port", type="port", value=8080, option=None),
            _ConfigItem(index=2, label="Hostname", key="hostname", type="text", value="myhost", option=opt),
        ]
        svc = ServiceTemplate(
            name="t", display_name="T", category="C", description="D",
            install_method="docker-compose",
        )
        result = _finalize_config(items, svc)
        self.assertEqual(result["port"], 8080)
        self.assertEqual(result["config_values"]["hostname"], "myhost")
        self.assertEqual(result["config_rendered"]["hostname"], "myhost")

    def test_bool_rendering_with_custom_values(self):
        opt = ConfigOption(
            key="signup", label="Allow signup", type="bool", default=True,
            true_value="true", false_value="false",
        )
        items = [
            _ConfigItem(index=1, label="Signup", key="signup", type="bool", value=False, option=opt),
        ]
        svc = ServiceTemplate(
            name="t", display_name="T", category="C", description="D",
            install_method="docker-compose",
        )
        result = _finalize_config(items, svc)
        self.assertEqual(result["config_rendered"]["signup"], "false")
        self.assertFalse(result["config_values"]["signup"])

    def test_bool_rendering_true(self):
        opt = ConfigOption(
            key="flag", label="Flag", type="bool", default=False,
            true_value="yes", false_value="no",
        )
        items = [
            _ConfigItem(index=1, label="Flag", key="flag", type="bool", value=True, option=opt),
        ]
        svc = ServiceTemplate(
            name="t", display_name="T", category="C", description="D",
            install_method="docker-compose",
        )
        result = _finalize_config(items, svc)
        self.assertEqual(result["config_rendered"]["flag"], "yes")

    def test_no_port_returns_none(self):
        opt = ConfigOption(key="tz", label="Timezone", type="text", default="UTC")
        items = [
            _ConfigItem(index=1, label="Timezone", key="tz", type="text", value="US/Pacific", option=opt),
        ]
        svc = ServiceTemplate(
            name="t", display_name="T", category="C", description="D",
            install_method="docker-compose",
        )
        result = _finalize_config(items, svc)
        self.assertIsNone(result["port"])


# ---------------------------------------------------------------------------
# _write_toml — subtable support
# ---------------------------------------------------------------------------

class WriteTomlSubtableTests(unittest.TestCase):

    def test_flat_table_roundtrip(self):
        data = {
            "tool": {"version": "1.0"},
            "ports": {"web": 8080},
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            path = Path(f.name)
        try:
            _write_toml(path, data)
            with open(path, "rb") as fh:
                loaded = tomllib.load(fh)
            self.assertEqual(loaded["tool"]["version"], "1.0")
            self.assertEqual(loaded["ports"]["web"], 8080)
        finally:
            path.unlink(missing_ok=True)

    def test_subtable_roundtrip(self):
        data = {
            "service_config": {
                "open-webui": {"signup": True, "hostname": "myhost"},
                "n8n": {"timezone": "UTC"},
            },
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            path = Path(f.name)
        try:
            _write_toml(path, data)
            with open(path, "rb") as fh:
                loaded = tomllib.load(fh)
            self.assertEqual(loaded["service_config"]["open-webui"]["signup"], True)
            self.assertEqual(loaded["service_config"]["open-webui"]["hostname"], "myhost")
            self.assertEqual(loaded["service_config"]["n8n"]["timezone"], "UTC")
        finally:
            path.unlink(missing_ok=True)

    def test_mixed_scalars_and_subtables(self):
        data = {
            "ports": {"web": 8080},
            "service_config": {
                "svc1": {"key1": "val1"},
            },
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            path = Path(f.name)
        try:
            _write_toml(path, data)
            with open(path, "rb") as fh:
                loaded = tomllib.load(fh)
            self.assertEqual(loaded["ports"]["web"], 8080)
            self.assertEqual(loaded["service_config"]["svc1"]["key1"], "val1")
        finally:
            path.unlink(missing_ok=True)

    def test_triple_nesting_raises(self):
        data = {
            "a": {"b": {"c": {"d": "too deep"}}},
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            path = Path(f.name)
        try:
            with self.assertRaises(ValueError):
                _write_toml(path, data)
        finally:
            path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# _deep_merge — dict-of-dicts support
# ---------------------------------------------------------------------------

class DeepMergeTests(unittest.TestCase):

    def test_flat_tables_merge(self):
        base = {"ports": {"web": 8080}, "host": {"group": "ai-stack"}}
        override = {"ports": {"api": 5000}}
        result = _deep_merge(base, override)
        self.assertEqual(result["ports"], {"web": 8080, "api": 5000})
        self.assertEqual(result["host"]["group"], "ai-stack")

    def test_subtable_merge(self):
        base = {
            "service_config": {
                "svc1": {"key1": "val1", "key2": "val2"},
                "svc2": {"key3": "val3"},
            },
        }
        override = {
            "service_config": {
                "svc1": {"key2": "updated"},
                "svc3": {"key4": "val4"},
            },
        }
        result = _deep_merge(base, override)
        self.assertEqual(result["service_config"]["svc1"]["key1"], "val1")
        self.assertEqual(result["service_config"]["svc1"]["key2"], "updated")
        self.assertEqual(result["service_config"]["svc2"]["key3"], "val3")
        self.assertEqual(result["service_config"]["svc3"]["key4"], "val4")

    def test_override_scalar_replaces(self):
        base = {"tool": {"version": "1.0"}}
        override = {"tool": {"version": "2.0"}}
        result = _deep_merge(base, override)
        self.assertEqual(result["tool"]["version"], "2.0")

    def test_new_top_level_key(self):
        base = {"a": {"x": 1}}
        override = {"b": {"y": 2}}
        result = _deep_merge(base, override)
        self.assertEqual(result["a"]["x"], 1)
        self.assertEqual(result["b"]["y"], 2)

    def test_none_override(self):
        base = {"a": {"x": 1}}
        result = _deep_merge(base, None)
        self.assertEqual(result["a"]["x"], 1)


# ---------------------------------------------------------------------------
# Persistence round-trip
# ---------------------------------------------------------------------------

class PersistenceRoundTripTests(unittest.TestCase):

    def test_save_and_load_service_config(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tool_root = Path(tmpdir)
            cfg = default_config()
            values = {"hostname": "myhost", "timezone": "US/Eastern"}
            cfg = save_service_config(tool_root, cfg, "n8n", values)
            loaded = load_service_config(cfg, "n8n")
            self.assertEqual(loaded["hostname"], "myhost")
            self.assertEqual(loaded["timezone"], "US/Eastern")

    def test_load_nonexistent_returns_empty(self):
        cfg = default_config()
        loaded = load_service_config(cfg, "nonexistent")
        self.assertEqual(loaded, {})

    def test_save_overwrites_previous(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tool_root = Path(tmpdir)
            cfg = default_config()
            cfg = save_service_config(tool_root, cfg, "svc", {"a": "1"})
            cfg = save_service_config(tool_root, cfg, "svc", {"a": "2", "b": "3"})
            loaded = load_service_config(cfg, "svc")
            self.assertEqual(loaded["a"], "2")
            self.assertEqual(loaded["b"], "3")

    def test_multiple_services_independent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tool_root = Path(tmpdir)
            cfg = default_config()
            cfg = save_service_config(tool_root, cfg, "svc1", {"k": "v1"})
            cfg = save_service_config(tool_root, cfg, "svc2", {"k": "v2"})
            self.assertEqual(load_service_config(cfg, "svc1")["k"], "v1")
            self.assertEqual(load_service_config(cfg, "svc2")["k"], "v2")

    def test_config_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tool_root = Path(tmpdir)
            cfg = default_config()
            cfg = save_service_config(tool_root, cfg, "open-webui", {
                "signup": True,
                "default_role": "user",
            })
            config_path = tool_root / "config.toml"
            with open(config_path, "rb") as fh:
                reloaded = tomllib.load(fh)
            sc = reloaded.get("service_config", {}).get("open-webui", {})
            self.assertTrue(sc["signup"])
            self.assertEqual(sc["default_role"], "user")


# ---------------------------------------------------------------------------
# Template loading validation
# ---------------------------------------------------------------------------

class TemplateLoadTests(unittest.TestCase):

    def test_all_templates_load(self):
        from lib.services import load_all
        templates_dir = ROOT / "templates"
        if not templates_dir.exists():
            self.skipTest("templates dir not found")
        templates = load_all(templates_dir)
        self.assertGreater(len(templates), 0)
        for t in templates:
            self.assertTrue(t.name)
            self.assertTrue(t.display_name)
            self.assertTrue(t.category)

    def test_config_options_parsed_for_known_templates(self):
        from lib.services import load_all
        templates_dir = ROOT / "templates"
        if not templates_dir.exists():
            self.skipTest("templates dir not found")
        templates = load_all(templates_dir)
        by_name = {t.name: t for t in templates}

        if "open-webui" in by_name:
            ow = by_name["open-webui"]
            self.assertGreater(len(ow.config_options), 0)
            keys = [o.key for o in ow.config_options]
            self.assertIn("signup", keys)

        if "traefik" in by_name:
            tr = by_name["traefik"]
            keys = [o.key for o in tr.config_options]
            self.assertIn("http_port", keys)
            self.assertIn("https_port", keys)

        if "textgen-full" in by_name:
            tg = by_name["textgen-full"]
            keys = [o.key for o in tg.config_options]
            self.assertIn("api_port", keys)


if __name__ == "__main__":
    unittest.main()
