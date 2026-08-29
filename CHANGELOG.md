# Changelog

All notable Handoff changes are recorded here.

## Version 2 - in development

### Added

- A first-class working-directory field with a native folder browser.
- Remembered working-directory settings under `%LOCALAPPDATA%\\Handoff\\settings.json` on Windows.
- A dedicated `Working Directory` instruction in generated handoffs.
- Secure Anthropic API-key storage through the operating system credential manager.
- Safe migration from legacy plaintext `.handoff_config` storage.
- A visible `2.0-dev` marker in the window title.
- Automated tests for prompt context, settings, model IDs, clean copying, and file reveal.

### Changed

- Cloud Sonnet summaries now use the current `claude-sonnet-5` model ID.
- Cloud Haiku summaries remain pinned to `claude-haiku-4-5-20251001`.
- Model results now cross a thread-safe queue before updating CustomTkinter.
- Cloud model selection is captured on the UI thread before generation begins.
- Copied and exported summaries omit the internal ships-log confirmation notice.
- Exported files are revealed with Explorer, Finder, or the Linux file manager as appropriate.
- Dependency floors now cover requests and secure credential storage.
- Packaging excludes unrelated notebook, plotting, Qt, scientific, and optional cloud-provider stacks from shared Python environments.

### Fixed

- Fixed Anthropic API keys being saved as plaintext in the home directory.
- Fixed background workers scheduling CustomTkinter callbacks directly.
- Fixed macOS and Linux exports attempting to launch Windows Explorer.
- Fixed ships-log write failures interrupting an otherwise successful generated summary.
- Fixed corrupted checkmark characters in visible status text and exported-copy cleanup.
