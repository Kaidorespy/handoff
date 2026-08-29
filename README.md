# Handoff

![Version](https://img.shields.io/badge/version-2_in_development-c084fc)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Summarize an expiring AI session with a fresh local or cloud model, preserving the context needed to resume work quickly.

## Features

- Generate structured handoffs with Ollama or the Anthropic API
- Record the exact stopped task, working directory, touched files, and last error
- Remember the most recently selected working directory
- Chain a new summary to the previous ships-log entry
- Automatically maintain `~/ships-log.md`
- Export standalone Markdown copies under `~/Downloads/handoffs`
- Copy summaries without internal auto-save notices
- Store Anthropic credentials in the operating system’s secure credential manager

## Install

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Cloud setup

Select **Set API Key** and enter an Anthropic API key. Handoff stores newly entered keys through `keyring`, backed by the operating system’s credential manager. It does not write new keys to plaintext configuration files.

Version 2 can read the following existing sources:

1. `ANTHROPIC_API_KEY`
2. `~/.keywallet.json`
3. The operating-system credential manager
4. Legacy `~/.handoff_config`

When secure credential storage is available, a legacy `.handoff_config` key is migrated and the plaintext file is removed only after the secure write succeeds.

## Usage

1. Paste the conversation into the left panel.
2. Add any useful recovery context:
   - **Stopped mid-task on** — the exact pickup point
   - **Working directory** — browse to the project folder; it is remembered
   - **Recently touched files** — paths and line numbers
   - **Last error/output** — the failure or terminal output at the stopping point
   - **Link to most recent handoff** — continue an existing chain
3. Choose local Ollama or cloud Haiku/Sonnet.
4. Select **Generate Handoff**.
5. Copy the clean summary or export a standalone Markdown file.

The cloud choices currently use `claude-haiku-4-5-20251001` and `claude-sonnet-5`.

## Development

Run the tests with:

```powershell
python -m unittest discover -s tests -v
```

Version 2 changes are recorded in [CHANGELOG.md](CHANGELOG.md).

## Build

```powershell
pyinstaller --noconfirm Handoff.spec
```

## License

MIT
