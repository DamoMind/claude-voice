# voice-claude

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![macOS](https://img.shields.io/badge/platform-macOS-lightgrey.svg)](https://www.apple.com/macos/)

Voice interaction system for Claude Code on macOS. Speak to Claude instead of typing.

## Features

- **Voice Input**: Press hotkey → speak → text sent to iTerm2
- **Voice Output**: Claude responses read aloud via TTS
- **Auto Mode**: Automatically responds to Claude's questions with voice
- **Menu Bar App**: Status indicator and quick settings
- **MCP Server**: Direct voice tools integration with Claude Code

## Components

### 1. Python Menu Bar App (`voice_claude/`)

A macOS menu bar application that:
- Captures voice via global hotkeys (Ctrl+Shift+V)
- Transcribes speech using whisper.cpp
- Sends text to iTerm2 via AppleScript
- Monitors Claude output and reads responses

### 2. MCP Server Plugin (`claude-code-plugin/`)

An MCP server providing voice tools directly to Claude Code:
- `voice_input` - Record and transcribe speech
- `voice_output` - Text-to-speech output
- `voice_ask` - Ask question and get voice response
- `voice_confirm` - Yes/no voice confirmation
- `voice_choice` - Present options and get voice selection

## Requirements

- macOS 12.0+ (Monterey or later)
- Python 3.10+
- Node.js 18+ (for MCP server)
- [sox](https://sox.sourceforge.net/) - Audio recording
- [whisper.cpp](https://github.com/ggerganov/whisper.cpp) - Speech recognition

## Installation

### 1. Install System Dependencies

```bash
# Install sox for audio recording
brew install sox

# Install whisper.cpp for speech recognition
brew install whisper-cpp

# Download whisper model
mkdir -p ~/.cache/whisper
curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin \
  -o ~/.cache/whisper/ggml-base.bin
```

### 2. Install Python Package

```bash
# Clone the repository
git clone https://github.com/user/voice-claude.git
cd voice-claude

# Install dependencies
pip install -r requirements.txt

# Or install as package
pip install -e .
```

### 3. Grant macOS Permissions

First run will prompt for permissions. Grant access in **System Settings > Privacy & Security**:

- **Microphone** - For voice recording
- **Accessibility** - For global hotkeys
- **Speech Recognition** - For transcription
- **Automation > iTerm2** - For terminal control

### 4. Setup MCP Server for Claude Code

This allows Claude Code to use voice tools directly (without the menu bar app).

```bash
# Install MCP server dependencies
cd claude-code-plugin/mcp-server
npm install
```

**Option A: Add to global Claude Code config** (`~/.claude.json`):

```json
{
  "mcpServers": {
    "voice-claude": {
      "command": "node",
      "args": ["/absolute/path/to/voice-claude/claude-code-plugin/mcp-server/index.js"]
    }
  }
}
```

**Option B: Add to project-level config** (`.mcp.json` in project root):

```json
{
  "mcpServers": {
    "voice-claude": {
      "command": "node",
      "args": ["./claude-code-plugin/mcp-server/index.js"]
    }
  }
}
```

After configuration, restart Claude Code. You can verify by running `/mcp` to see available tools.

## Usage

### Method 1: Menu Bar App (Standalone)

Best for: Using voice input with any terminal application.

```bash
# Run with menu bar
python -m voice_claude

# Or CLI only
python -m voice_claude --no-menubar
```

### Method 2: MCP Server in Claude Code

Best for: Direct voice interaction within Claude Code sessions.

After installing the MCP server, Claude Code gains access to these voice tools:

| Tool | Description | Example Use |
|------|-------------|-------------|
| `voice_input` | Record and transcribe speech | "Use voice_input to get my next instruction" |
| `voice_output` | Speak text aloud | "Use voice_output to read this summary" |
| `voice_ask` | Ask question, get voice answer | "Use voice_ask to ask what file to edit" |
| `voice_confirm` | Yes/no voice confirmation | "Use voice_confirm to check if I should proceed" |
| `voice_choice` | Present options, get selection | "Use voice_choice with options A, B, C" |

**Example prompts to Claude Code:**

```
# Ask Claude to use voice input
"Listen to my voice for the next instruction"

# Ask Claude to read response aloud
"Read your response out loud using voice"

# Voice-driven workflow
"Use voice to ask me questions as we build this feature"
```

### Method 3: Menu Bar App + Claude Code (Combined)

Run both for maximum flexibility:
- Menu bar app: `Ctrl+Shift+V` for quick voice input anytime
- MCP server: Claude can proactively use voice tools

## Hotkeys (Menu Bar App)

| Hotkey | Action |
|--------|--------|
| `Ctrl+Shift+V` | Start/stop recording |
| `Ctrl+Shift+A` | Toggle auto mode |

### Workflow (Menu Bar App)

1. Open iTerm2 and start Claude Code
2. Press `Ctrl+Shift+V` to start recording
3. Speak your command (e.g., "help me write a function to sort a list")
4. Press `Ctrl+Shift+V` again or wait for silence
5. Text is sent to Claude Code

### Auto Mode

In auto mode (`Ctrl+Shift+A`):
- Claude's responses are read aloud
- Questions are automatically detected
- Voice recording starts for expected responses

## Configuration

Create `~/.voice-claude/config.json`:

```json
{
  "hotkey": "ctrl+shift+v",
  "speech_language": "zh-CN",
  "speech_timeout": 5.0,
  "tts_voice": "Tingting",
  "tts_short_threshold": 100,
  "tts_enabled": true,
  "openai_tts_voice": "nova"
}
```

### Available TTS Voices

```bash
# List all macOS voices
say -v ?

# Common Chinese voices:
# - Tingting (Mandarin female)
# - Meijia (Taiwanese female)
# - Sin-ji (Cantonese female)
```

### Environment Variables

```bash
# For OpenAI TTS (long text fallback)
export OPENAI_API_KEY="sk-..."

# Or Azure OpenAI TTS
export AZURE_OPENAI_API_KEY="..."
export AZURE_TTS_ENDPOINT="https://..."
```

## Project Structure

```
voice-claude/
├── voice_claude/           # Python package
│   ├── __init__.py
│   ├── __main__.py         # Entry point
│   ├── app.py              # Main application
│   ├── config.py           # Configuration
│   ├── speech_input.py     # Speech recognition
│   ├── tts_output.py       # Text-to-speech
│   ├── output_monitor.py   # iTerm2 monitoring
│   └── iterm_bridge.py     # iTerm2 AppleScript
├── claude-code-plugin/     # MCP server plugin
│   ├── mcp-server/
│   │   ├── index.js        # MCP server
│   │   └── package.json
│   └── commands/           # Claude Code slash commands
├── requirements.txt
├── pyproject.toml
├── LICENSE
└── README.md
```

## Development

### Test Individual Modules

```bash
# Test iTerm2 connection
python -m voice_claude.iterm_bridge

# Test speech recognition
python -m voice_claude.speech_input

# Test TTS output
python -m voice_claude.tts_output
```

### Run MCP Server Standalone

```bash
cd claude-code-plugin/mcp-server
node index.js
```

## Troubleshooting

### Permission Issues

1. Open **System Settings > Privacy & Security**
2. Add Terminal/Python to required permissions
3. Restart the application

### Speech Recognition Not Working

1. Verify microphone permission is granted
2. Check sox is installed: `which rec`
3. Check whisper model exists: `ls ~/.cache/whisper/`
4. Test recording: `rec -r 16000 -c 1 test.wav trim 0 3`

### Hotkeys Not Responding

1. Grant Accessibility permission
2. Check for conflicts with other apps
3. Try alternative hotkey in config

### iTerm2 Integration Issues

1. Grant Automation permission for iTerm2
2. Ensure iTerm2 is running
3. Test AppleScript: `osascript -e 'tell application "iTerm2" to activate'`

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## License

Apache License 2.0 - see [LICENSE](LICENSE) for details.

## Acknowledgments

- [whisper.cpp](https://github.com/ggerganov/whisper.cpp) - Fast speech recognition
- [rumps](https://github.com/jaredks/rumps) - macOS menu bar apps
- [pynput](https://github.com/moses-palmer/pynput) - Global hotkeys
- [MCP](https://github.com/modelcontextprotocol/sdk) - Model Context Protocol
