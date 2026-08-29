import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class PromptTests(unittest.TestCase):
    def test_working_directory_is_preserved(self):
        prompt = main.build_prompt(
            "conversation", "fixing tests", r"C:\Projects\app", "main.py:20", "failed", "prior"
        )
        self.assertIn(r"Working directory: C:\Projects\app", prompt)
        self.assertIn("stopped mid-task on: fixing tests", prompt)
        self.assertIn("Recently touched files: main.py:20", prompt)
        self.assertIn("This continues from a previous handoff: prior", prompt)

    def test_minimal_prompt_has_no_empty_context_sections(self):
        self.assertEqual(
            main.build_prompt("hello"),
            "Here's the conversation to summarize:\n\nhello"
        )


class SettingsTests(unittest.TestCase):
    def test_invalid_json_returns_empty_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text("invalid", encoding="utf-8")
            with patch.object(main, "SETTINGS_PATH", path):
                self.assertEqual(main.load_settings(), {})

    def test_settings_save_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "settings.json"
            with patch.object(main, "SETTINGS_PATH", path):
                main.save_settings({"working_directory": "C:/café"})
            self.assertEqual(
                json.loads(path.read_text(encoding="utf-8"))["working_directory"], "C:/café"
            )
            self.assertFalse(path.with_suffix(".tmp").exists())

    def test_legacy_key_is_removed_only_after_secure_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            legacy = Path(directory) / ".handoff_config"
            legacy.write_text("secret", encoding="utf-8")
            fake_app = main.HandoffApp.__new__(main.HandoffApp)
            with patch.object(main, "CONFIG_PATH", legacy), patch.object(main, "HAS_KEYRING", True), \
                 patch.object(main.keyring, "get_password", side_effect=[None, "secret"]), \
                 patch.object(main.keyring, "set_password") as set_password:
                fake_app._migrate_legacy_api_key()
            set_password.assert_called_once_with(main.KEYRING_SERVICE, main.KEYRING_USERNAME, "secret")
            self.assertFalse(legacy.exists())

    def test_failed_legacy_migration_keeps_plaintext_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            legacy = Path(directory) / ".handoff_config"
            legacy.write_text("secret", encoding="utf-8")
            fake_app = main.HandoffApp.__new__(main.HandoffApp)
            with patch.object(main, "CONFIG_PATH", legacy), patch.object(main, "HAS_KEYRING", True), \
                 patch.object(main.keyring, "get_password", side_effect=RuntimeError("vault unavailable")):
                fake_app._migrate_legacy_api_key()
            self.assertTrue(legacy.exists())


class OutputTests(unittest.TestCase):
    def test_copy_text_omits_internal_save_notice(self):
        text = "## Handoff\n\nContent\n\n---\n✓ Auto-saved to ships-log.md"
        self.assertEqual(main.strip_save_notice(text), "## Handoff\n\nContent")

    def test_current_cloud_models_are_selected(self):
        self.assertEqual(main.CLOUD_MODELS["sonnet"], "claude-sonnet-5")
        self.assertEqual(main.CLOUD_MODELS["haiku"], "claude-haiku-4-5-20251001")

    def test_file_reveal_uses_windows_explorer(self):
        with patch.object(main.sys, "platform", "win32"), patch.object(main.subprocess, "Popen") as popen:
            main.reveal_file(Path(r"C:\handoffs\latest.md"))
        popen.assert_called_once_with(["explorer", "/select,", r"C:\handoffs\latest.md"])


if __name__ == "__main__":
    unittest.main()
