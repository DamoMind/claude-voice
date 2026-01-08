# voice-claude Plugin for Claude Code

Voice interaction plugin for Claude Code - speak commands and hear responses.

## Features

- **Voice Input**: Speak instead of typing commands
- **Voice Output**: Hear responses read aloud (TTS)
- **Voice Confirmation**: Answer yes/no questions by voice
- **Voice Choice**: Select numbered options by voice
- **Automatic TTS**: Hooks that announce when tasks complete

## Installation

### Prerequisites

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

### Install Plugin

```bash
# From GitHub (when published)
claude plugin install voice-claude/voice-claude-plugin

# Or from local directory
claude plugin install /path/to/claude-code-plugin
```

### Install MCP Server Dependencies

```bash
cd ~/.claude/plugins/voice-claude/mcp-server
npm install
```

## Usage

### Slash Commands

| Command | Description |
|---------|-------------|
| `/voice` | Start voice input - speak your command |
| `/speak [text]` | Read text aloud (or summarize last response) |
| `/voice-mode` | Enable full voice interaction mode |

### MCP Tools

The plugin provides these tools that Claude can use:

| Tool | Description |
|------|-------------|
| `voice_input` | Record and transcribe voice |
| `voice_output` | Speak text aloud |
| `voice_ask` | Ask a question and get voice answer |
| `voice_confirm` | Get yes/no confirmation by voice |
| `voice_choice` | Present options and get selection by voice |

### Hooks

- **PostToolUse (AskUserQuestion)**: Announces when a question is asked
- **Stop**: Announces when a task completes

## Configuration

The plugin uses these defaults:

- **Language**: Chinese (zh)
- **TTS Voice**: Tingting (macOS Chinese voice)
- **Whisper Model**: ggml-base.bin

To customize, edit the MCP server's CONFIG object in `mcp-server/index.js`.

## Example Workflows

### Voice-Only Interaction

1. Type `/voice-mode` to enable voice mode
2. Type `/voice` and speak your request
3. Claude responds and asks questions via voice
4. Answer by speaking

### Quick Voice Input

1. Type `/voice`
2. Speak: "Create a new React component called Button"
3. Claude processes your request

### Hear Responses

1. After Claude responds, type `/speak`
2. Claude reads a summary of the response

## Supported Languages

- **Chinese**: Full support (default)
- **English**: Change `CONFIG.language` to "en" and `CONFIG.ttsVoice` to "Samantha"

## Troubleshooting

### "sox not found"
```bash
brew install sox
```

### "whisper-cli not found"
```bash
brew install whisper-cpp
```

### "Whisper model not found"
```bash
mkdir -p ~/.cache/whisper
curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin \
  -o ~/.cache/whisper/ggml-base.bin
```

### No audio recording
- Check microphone permissions in System Settings > Privacy & Security > Microphone
- Make sure Terminal.app or iTerm2 has microphone access

## License

Apache License 2.0
