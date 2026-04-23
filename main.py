"""Handoff - Summarize dying sessions with a fresh model."""

import os
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_OLLAMA_MODEL = "qwen3-coder:480b-cloud"  # Ollama cloud model, change via Model button

# === Theme: Soft lavender on dark ===
COLORS = {
    "bg": "#1a1a1a",
    "surface": "#252525",
    "surface_hover": "#2f2f2f",
    "accent": "#c084fc",
    "accent_hover": "#a855f7",
    "accent_dim": "#9333ea",
    "text": "#fafafa",
    "text_dim": "#a3a3a3",
    "border": "#404040",
    "success": "#22c55e",
    "error": "#ef4444",
}

CONFIG_PATH = Path.home() / ".handoff_config"
OLLAMA_MODEL_PATH = Path.home() / ".handoff_ollama_model"
HANDOFF_DIR = Path.home() / "Downloads" / "handoffs"
SHIPS_LOG = Path.home() / "ships-log.md"

SYSTEM_PROMPT = """You are a technical summarizer. Given a conversation transcript between a user and Claude, extract:

1. **What was being worked on** - the main task or project
2. **Current state** - where things left off, what's built/done
3. **Key decisions made** - important choices or directions taken
4. **Next steps** - what was planned or implied as next
5. **Important context** - anything the next instance needs to know

Be dry and technical. No fluff. Bullet points. This is a handoff document for the next Claude instance to pick up where this one left off.

Format:
```
## Handoff: [brief title]

### Working On
- ...

### Current State
- ...

### Key Decisions
- ...

### Next Steps
- ...

### Context
- ...
```

Additional sections to include if the user provides them:

If the user provides a "stopped mid-task on" note, add it prominently at the top:
```
### Stopped Mid-Task
> [exact thing they were doing]
```
This is the most important pickup point for the next instance.

If the user provides "recently touched files", add them right after Stopped Mid-Task (or at the top if no mid-task):
```
### Recently Touched
- `filepath:line` - brief note if provided
```

If the user provides a "last error/output", include it:
```
### Last Output
```
[the error or output, formatted as code block]
```
```

If the user indicates this is part of a chain with a previous handoff, add at the very top:
```
### Continues From
> [reference to previous handoff]
```"""


class HandoffApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Handoff")
        self.geometry("720x700")
        self.configure(fg_color=COLORS["bg"])
        self.minsize(600, 600)

        self.api_key = self.load_api_key()
        self.ollama_model = self.load_ollama_model()

        HANDOFF_DIR.mkdir(parents=True, exist_ok=True)

        self.setup_ui()

    def load_ollama_model(self) -> str:
        """Load Ollama model from config or return default."""
        if OLLAMA_MODEL_PATH.exists():
            return OLLAMA_MODEL_PATH.read_text().strip() or DEFAULT_OLLAMA_MODEL
        return DEFAULT_OLLAMA_MODEL

    def save_ollama_model(self, model: str):
        """Save Ollama model preference."""
        OLLAMA_MODEL_PATH.write_text(model)
        self.ollama_model = model

    def load_api_key(self) -> str:
        """Load API key from env, keywallet, or config file."""
        # Try environment first
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if key:
            return key

        # Try KeyWallet
        keywallet_path = Path.home() / ".keywallet.json"
        if keywallet_path.exists():
            try:
                import json
                wallet = json.loads(keywallet_path.read_text(encoding="utf-8"))
                key = wallet.get("anthropic", "")
                if key:
                    return key
            except:
                pass

        # Try config file (legacy)
        if CONFIG_PATH.exists():
            return CONFIG_PATH.read_text().strip()

        return ""

    def save_api_key(self, key: str):
        """Save API key to config file."""
        CONFIG_PATH.write_text(key)
        self.api_key = key

    def setup_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))

        title = ctk.CTkLabel(
            header, text="Handoff",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS["accent"]
        )
        title.pack(side="left")

        subtitle = ctk.CTkLabel(
            header, text="Summarize dying sessions",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_dim"]
        )
        subtitle.pack(side="left", padx=(15, 0), pady=(8, 0))

        # API key indicator
        self.key_status = ctk.CTkLabel(
            header, text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_dim"]
        )
        self.key_status.pack(side="right")
        self.update_key_status()

        # Main content - two panels
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=10)

        # Input panel
        input_frame = ctk.CTkFrame(content, fg_color=COLORS["surface"], corner_radius=12)
        input_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        input_header = ctk.CTkFrame(input_frame, fg_color="transparent")
        input_header.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(
            input_header, text="Paste conversation:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["text"]
        ).pack(side="left")

        clear_btn = ctk.CTkButton(
            input_header, text="Clear", width=60, height=24,
            fg_color="transparent",
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_dim"],
            command=self.clear_input
        )
        clear_btn.pack(side="right")

        self.input_text = ctk.CTkTextbox(
            input_frame,
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=12)
        )
        self.input_text.pack(fill="both", expand=True, padx=10, pady=(0, 5))

        # Optional context fields in a collapsible-ish area
        context_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        context_frame.pack(fill="x", padx=10, pady=(0, 10))

        # Last task field
        ctk.CTkLabel(
            context_frame, text="Stopped mid-task on:",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=5)

        self.last_task = ctk.CTkEntry(
            context_frame,
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            border_color=COLORS["border"],
            placeholder_text="e.g. editing audiofy/ui.py line 47"
        )
        self.last_task.pack(fill="x", padx=0, pady=(2, 6))

        # Recently touched files
        ctk.CTkLabel(
            context_frame, text="Recently touched files:",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=5)

        self.touched_files = ctk.CTkEntry(
            context_frame,
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            border_color=COLORS["border"],
            placeholder_text="e.g. renderer.py:45, dashboard.html, utils.py:120"
        )
        self.touched_files.pack(fill="x", padx=0, pady=(2, 6))

        # Last error/output
        ctk.CTkLabel(
            context_frame, text="Last error/output:",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=5)

        self.last_error = ctk.CTkTextbox(
            context_frame,
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            height=50,
            font=ctk.CTkFont(size=11)
        )
        self.last_error.pack(fill="x", padx=0, pady=(2, 6))

        # Link previous handoff checkbox
        self.link_previous_var = ctk.BooleanVar(value=False)
        self.link_previous = ctk.CTkCheckBox(
            context_frame,
            text="Link to most recent handoff",
            variable=self.link_previous_var,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_dim"],
            font=ctk.CTkFont(size=11)
        )
        self.link_previous.pack(anchor="w", padx=5, pady=(2, 0))

        # Output panel
        output_frame = ctk.CTkFrame(content, fg_color=COLORS["surface"], corner_radius=12)
        output_frame.pack(side="right", fill="both", expand=True, padx=(5, 0))

        output_header = ctk.CTkFrame(output_frame, fg_color="transparent")
        output_header.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(
            output_header, text="Handoff summary:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COLORS["text"]
        ).pack(side="left")

        copy_btn = ctk.CTkButton(
            output_header, text="Copy", width=60, height=24,
            fg_color="transparent",
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_dim"],
            command=self.copy_output
        )
        copy_btn.pack(side="right")

        self.output_text = ctk.CTkTextbox(
            output_frame,
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=12)
        )
        self.output_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Bottom controls
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=20, pady=(10, 20))

        # API key button
        key_btn = ctk.CTkButton(
            controls, text="Set API Key", width=100, height=36,
            fg_color=COLORS["surface"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            command=self.prompt_api_key
        )
        key_btn.pack(side="left")

        # Provider toggle (Local vs Cloud)
        provider_frame = ctk.CTkFrame(controls, fg_color="transparent")
        provider_frame.pack(side="left", padx=(20, 0))

        self.provider_var = ctk.StringVar(value="cloud")
        provider_toggle = ctk.CTkSegmentedButton(
            provider_frame, values=["local", "cloud"],
            variable=self.provider_var,
            fg_color=COLORS["surface"],
            selected_color=COLORS["success"],
            selected_hover_color="#16a34a",
            unselected_color=COLORS["surface"],
            unselected_hover_color=COLORS["surface_hover"],
            command=self._on_provider_change
        )
        provider_toggle.pack(side="left")

        # Local model button (hidden by default)
        self.local_model_btn = ctk.CTkButton(
            controls, text=f"Model: {self.ollama_model}", width=200, height=36,
            fg_color=COLORS["surface"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            command=self.prompt_ollama_model
        )
        # Don't pack yet - shown when local is selected

        # Model selector (for cloud)
        self.model_frame = ctk.CTkFrame(controls, fg_color="transparent")
        self.model_frame.pack(side="left", padx=(10, 0))

        ctk.CTkLabel(
            self.model_frame, text="Model:",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_dim"]
        ).pack(side="left", padx=(0, 8))

        self.model_var = ctk.StringVar(value="haiku")
        self.model_menu = ctk.CTkSegmentedButton(
            self.model_frame, values=["haiku", "sonnet"],
            variable=self.model_var,
            fg_color=COLORS["surface"],
            selected_color=COLORS["accent"],
            selected_hover_color=COLORS["accent_hover"],
            unselected_color=COLORS["surface"],
            unselected_hover_color=COLORS["surface_hover"]
        )
        self.model_menu.pack(side="left")

        # Generate button
        self.generate_btn = ctk.CTkButton(
            controls, text="Generate Handoff", width=150, height=42,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#000000",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.generate_handoff
        )
        self.generate_btn.pack(side="right")

        # Save button
        self.save_btn = ctk.CTkButton(
            controls, text="Export Copy", width=100, height=36,
            fg_color=COLORS["surface"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            command=self.save_handoff,
            state="disabled"
        )
        self.save_btn.pack(side="right", padx=(0, 10))

    def update_key_status(self):
        if self.api_key:
            self.key_status.configure(text="API Key: ✓", text_color=COLORS["success"])
        else:
            self.key_status.configure(text="API Key: Missing", text_color=COLORS["error"])

    def _on_provider_change(self, value):
        """Handle provider toggle change."""
        if value == "local":
            # Hide cloud model selector, show local model button
            self.model_frame.pack_forget()
            self.local_model_btn.pack(side="left", padx=(10, 0))
            self.key_status.configure(text="Using Ollama (local)", text_color=COLORS["success"])
        else:
            # Hide local model button, show cloud model selector
            self.local_model_btn.pack_forget()
            self.model_frame.pack(side="left", padx=(10, 0))
            self.update_key_status()

    def prompt_ollama_model(self):
        """Show dialog to set Ollama model."""
        dialog = ctk.CTkInputDialog(
            text=f"Enter Ollama model name:\n(current: {self.ollama_model})",
            title="Set Local Model"
        )
        model = dialog.get_input()
        if model and model.strip():
            self.save_ollama_model(model.strip())
            self.local_model_btn.configure(text=f"Model: {self.ollama_model}")

    def prompt_api_key(self):
        """Show dialog to enter API key."""
        dialog = ctk.CTkInputDialog(
            text="Enter Anthropic API Key:",
            title="API Key"
        )
        key = dialog.get_input()
        if key and key.strip():
            self.save_api_key(key.strip())
            self.update_key_status()

    def clear_input(self):
        self.input_text.delete("1.0", "end")
        self.last_task.delete(0, "end")
        self.touched_files.delete(0, "end")
        self.last_error.delete("1.0", "end")
        self.link_previous_var.set(False)

    def copy_output(self):
        text = self.output_text.get("1.0", "end-1c")
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)

    def generate_handoff(self):
        use_local = self.provider_var.get() == "local"

        if not use_local:
            if not HAS_ANTHROPIC:
                self.output_text.delete("1.0", "end")
                self.output_text.insert("1.0", "Error: anthropic package not installed\npip install anthropic")
                return

            if not self.api_key:
                self.output_text.delete("1.0", "end")
                self.output_text.insert("1.0", "Error: No API key set\nClick 'Set API Key' to add your Anthropic API key")
                return

        conversation = self.input_text.get("1.0", "end-1c").strip()
        if not conversation:
            self.output_text.delete("1.0", "end")
            self.output_text.insert("1.0", "Paste a conversation first")
            return

        last_task = self.last_task.get().strip()
        touched_files = self.touched_files.get().strip()
        last_error = self.last_error.get("1.0", "end-1c").strip()
        link_previous = self.link_previous_var.get()

        self.generate_btn.configure(state="disabled", text="Generating...")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", f"Thinking... ({'local' if use_local else 'cloud'})")

        def do_generate():
            try:
                prompt = f"Here's the conversation to summarize:\n\n{conversation}"
                if last_task:
                    prompt += f"\n\nIMPORTANT - The user was literally stopped mid-task on: {last_task}"
                if touched_files:
                    prompt += f"\n\nRecently touched files: {touched_files}"
                if last_error:
                    prompt += f"\n\nLast error/output before stopping:\n```\n{last_error}\n```"
                if link_previous:
                    prev = self.get_previous_handoff()
                    if prev:
                        prompt += f"\n\nThis continues from a previous handoff: {prev}"

                if use_local:
                    # Use Ollama
                    summary = self._generate_ollama(prompt)
                else:
                    # Use Claude API
                    summary = self._generate_claude(prompt)

                self.after(0, lambda s=summary: self.show_result(s))

            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: self.show_error(msg))

        threading.Thread(target=do_generate, daemon=True).start()

    def _generate_claude(self, prompt: str) -> str:
        """Generate using Claude API."""
        client = anthropic.Anthropic(api_key=self.api_key)
        model = "claude-sonnet-4-5-20250929" if self.model_var.get() == "sonnet" else "claude-haiku-4-5-20251001"

        response = client.messages.create(
            model=model,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text

    def _generate_ollama(self, prompt: str) -> str:
        """Generate using local Ollama."""
        if not HAS_REQUESTS:
            raise Exception("requests package not installed\npip install requests")

        full_prompt = f"{SYSTEM_PROMPT}\n\n{prompt}"

        try:
            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": self.ollama_model,
                    "prompt": full_prompt,
                    "stream": False
                },
                timeout=120
            )
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                # Model not found - try to get available models
                try:
                    tags = requests.get("http://localhost:11434/api/tags", timeout=5).json()
                    models = [m["name"] for m in tags.get("models", [])][:5]
                    model_list = ", ".join(models) if models else "none found"
                    raise Exception(f"Model '{self.ollama_model}' not found.\n\nAvailable models: {model_list}\n\nClick 'Model' button to change.")
                except:
                    raise Exception(f"Model '{self.ollama_model}' not found.\n\nRun 'ollama list' to see available models.")
            raise
        except requests.exceptions.ConnectionError:
            raise Exception("Can't connect to Ollama.\n\nMake sure Ollama is running (ollama serve)")

        data = response.json()
        return data.get("response", "No response from Ollama")

    def show_result(self, summary: str):
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", summary)
        self.generate_btn.configure(state="normal", text="Generate Handoff")
        self.save_btn.configure(state="normal")

        # Auto-append to ships log
        self.append_to_ships_log(summary)

        # Show auto-save confirmation
        self.output_text.insert("end", f"\n\n---\n✓ Auto-saved to ships-log.md")

    def get_previous_handoff(self) -> str:
        """Get reference to the most recent handoff from ships log."""
        import re
        if not SHIPS_LOG.exists():
            return ""

        content = SHIPS_LOG.read_text(encoding="utf-8")
        # Find all handoff headers: ### YYYY-MM-DD HH:MM followed by ## Handoff: title
        # Pattern: ### timestamp\n\n## Handoff: title
        matches = re.findall(r'### (\d{4}-\d{2}-\d{2} \d{2}:\d{2})\n\n## Handoff: ([^\n]+)', content)
        if matches:
            timestamp, title = matches[-1]  # most recent
            return f"{timestamp} - {title}"

        # Fallback: just get the timestamp
        timestamps = re.findall(r'### (\d{4}-\d{2}-\d{2} \d{2}:\d{2})', content)
        if timestamps:
            return timestamps[-1]

        return ""

    def append_to_ships_log(self, summary: str):
        """Append handoff to the ships log with timestamp."""
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

        # Create log if doesn't exist
        if not SHIPS_LOG.exists():
            SHIPS_LOG.write_text("# Ships Log\n\n*Automatic record of handoffs between sessions.*\n\n---\n\n", encoding="utf-8")

        # Append entry
        entry = f"### {timestamp}\n\n{summary}\n\n---\n\n"

        with open(SHIPS_LOG, "a", encoding="utf-8") as f:
            f.write(entry)

    def show_error(self, error: str):
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", f"Error: {error}")
        self.generate_btn.configure(state="normal", text="Generate Handoff")

    def save_handoff(self):
        text = self.output_text.get("1.0", "end-1c")
        if not text:
            return

        # Remove the auto-save notice if present
        if "✓ Auto-saved to ships-log.md" in text:
            text = text.split("\n\n---\n✓ Auto-saved")[0]

        # Prompt for optional name
        dialog = ctk.CTkInputDialog(
            text="Name this handoff (optional):\nLeave blank for timestamp only",
            title="Export Handoff"
        )
        custom_name = dialog.get_input()

        # User cancelled
        if custom_name is None:
            return

        from datetime import datetime
        import subprocess
        import re

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if custom_name and custom_name.strip():
            # Sanitize the name for filename
            safe_name = re.sub(r'[<>:"/\\|?*]', '', custom_name.strip())
            safe_name = safe_name.replace(' ', '_')[:50]  # limit length
            filename = f"handoff_{timestamp}_{safe_name}.md"
        else:
            filename = f"handoff_{timestamp}.md"

        path = HANDOFF_DIR / filename

        HANDOFF_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

        # Clear text and show confirmation
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", f"✓ Saved to:\n{path}")
        self.save_btn.configure(state="disabled", text="Export Copy")

        # Open explorer to the file
        subprocess.Popen(['explorer', '/select,', str(path)])


def main():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

    app = HandoffApp()
    app.mainloop()


if __name__ == "__main__":
    main()
