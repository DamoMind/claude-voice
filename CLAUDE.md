# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Voice interaction system for Claude Code on macOS. Licensed under Apache-2.0.

Two components:
1. **voice_claude** - Python menubar app with global hotkeys for voice input/output via iTerm2
2. **claude-code-plugin** - MCP server plugin providing voice tools directly to Claude Code

## Commands

```bash
# Install with pip (recommended)
pip install -e .

# Or install dependencies only
pip install -r requirements.txt

# Development install with all extras
pip install -e ".[dev,macos-native]"

# Additional macOS dependencies
brew install sox              # Audio recording
brew install whisper-cpp      # Speech recognition

# Download whisper model
mkdir -p ~/.cache/whisper
curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin \
  -o ~/.cache/whisper/ggml-base.bin

# Run menubar app
python -m voice_claude
# or
voice-claude  # if installed with pip

# Run without menubar (CLI only)
python -m voice_claude --no-menubar

# Test individual modules
python -m voice_claude.iterm_bridge    # Test iTerm2 connection
python -m voice_claude.speech_input    # Test speech recognition
python -m voice_claude.tts_output      # Test text-to-speech

# MCP server (for Claude Code plugin)
cd claude-code-plugin/mcp-server && npm install

# Development commands
black voice_claude             # Format code
ruff check voice_claude        # Lint code
mypy voice_claude              # Type check
pytest                         # Run tests
```

## Architecture

### Python App (voice_claude/)

```
VoiceClaudeApp (app.py)
├── SpeechRecognizer (speech_input.py)  - sox recording + whisper transcription
├── TTSEngine (tts_output.py)           - macOS say + OpenAI TTS fallback
├── OutputMonitor (output_monitor.py)   - iTerm2 output polling + response detection
├── iterm_bridge.py                     - AppleScript commands for iTerm2
└── config.py                           - User config from ~/.voice-claude/config.json
```

**Interaction Modes** (`InteractionMode` in app.py):
- `MANUAL` - User presses Ctrl+Shift+V to toggle recording
- `AUTO` - OutputMonitor watches iTerm2, auto-reads responses, auto-records for questions
- `WAITING_RESPONSE` - Recording voice answer after detecting a question

**OutputMonitor Response Detection** (`ResponseType` in output_monitor.py):
- `QUESTION` - Detects yes/no prompts (patterns: "y/n", "Do you want", "是否")
- `CHOICE` - Detects numbered options (patterns: "1. ", "[1]", "请选择")
- `WAITING` - Detects input prompts (patterns: "Enter:", ">>>", "请输入")
- `COMPLETE` - Detects completion (patterns: "Done", "✓", "完成")

### MCP Server (claude-code-plugin/mcp-server/)

Node.js MCP server providing voice tools:
- `voice_input` - Record and transcribe (sox + whisper-cli)
- `voice_output` - Text-to-speech (macOS say)
- `voice_ask` - Speak question, record answer
- `voice_confirm` - Yes/no voice confirmation
- `voice_choice` - Present options, get voice selection

### macOS Permissions Required

- Microphone (for recording)
- Accessibility (for global hotkeys via pynput)
- Speech Recognition (for whisper)
- Automation > iTerm2 (for AppleScript control)

## Key Patterns

### iTerm2 Communication (iterm_bridge.py)

Uses AppleScript via `osascript -e`:
```python
run_applescript('tell application "iTerm2" ...')
```

Functions: `send_text_to_iterm()`, `get_visible_content()`, `is_iterm_running()`, `activate_iterm()`

### Speech Recognition Pipeline (speech_input.py)

1. sox `rec` command records to temp WAV file
2. Tries whisper-cli (whisper.cpp) first
3. Falls back to openai-whisper Python package
4. Returns transcribed text

### Voice Response Parsing (output_monitor.py)

`VoiceResponseParser.parse()` converts spoken responses:
- Yes/no: "是的", "好的", "yes" → "y" / "n"
- Numbers: "第二个", "two", "2" → "2"

## Configuration

User config: `~/.voice-claude/config.json`

```json
{
  "hotkey": "ctrl+shift+v",
  "speech_language": "zh-CN",
  "tts_voice": "Tingting",
  "tts_short_threshold": 100,
  "openai_tts_voice": "nova"
}
```

Environment variables:
- `OPENAI_API_KEY` - For OpenAI TTS (long text fallback)
- `AZURE_OPENAI_API_KEY` / `AZURE_TTS_ENDPOINT` - For Azure TTS

## Hotkeys

| Hotkey | Action |
|--------|--------|
| Ctrl+Shift+V | Toggle recording |
| Ctrl+Shift+A | Toggle auto mode |
