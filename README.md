# Handoff

![Status](https://img.shields.io/badge/status-100%25-brightgreen)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Mac%20%7C%20Linux-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Summarize dying Claude sessions with a fresh model.

## The Problem

Context collapses. Sessions die mid-thought. The current instance can't summarize itself without spending its last tokens on a eulogy.

## The Solution

Paste the conversation into Handoff. A fresh Sonnet (or Haiku) reads it and generates a technical summary:
- What was being worked on
- Current state
- Key decisions
- Next steps
- Important context

Paste that summary at the start of your next session. Instant warm start.

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

## Setup

1. Click "Set API Key"
2. Enter your Anthropic API key
3. Key is saved to ~/.handoff_config

## Usage

1. Copy your dying conversation
2. Paste into left panel
3. Fill in optional context:
   - **Stopped mid-task on** - exact thing you were doing
   - **Recently touched files** - e.g. `renderer.py:45, utils.py`
   - **Last error/output** - paste if you stopped on an error
   - **Link to most recent handoff** - for session chains
4. Choose model (local Ollama or cloud Haiku/Sonnet)
5. Click "Generate Handoff"
6. Copy the summary
7. Paste at start of next session

## Export

Click "Export Copy" to save a standalone file. You'll be prompted for an optional name - leave blank for timestamp-only naming.

## Ships Log

Every handoff auto-appends to `~/ships-log.md` with a timestamp. Use Handoff regularly and you'll have a running history of everything you worked on. Passive project tracking.

## Output Format

The generated handoff includes:
- **Continues From** - link to previous handoff (if chained)
- **Stopped Mid-Task** - exact pickup point
- **Recently Touched** - files with line numbers
- **Last Output** - error/output that caused the stop
- **Working On** - main task/project
- **Current State** - what's done
- **Key Decisions** - the why that usually gets lost
- **Next Steps** - actionable items
- **Context** - anything else the next instance needs

## License

MIT
