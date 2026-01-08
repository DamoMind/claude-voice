# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
voice-claude: Voice interaction for Claude Code on macOS

A voice interface for interacting with Claude Code in iTerm2.
Supports speech-to-text input and text-to-speech output.
"""

__version__ = "0.2.0"
__author__ = "voice-claude contributors"
__license__ = "Apache-2.0"

from .config import Config, config
from .speech_input import SpeechRecognizer, RecognitionState, RecognitionResult
from .tts_output import TTSEngine, list_macos_voices
from .output_monitor import OutputMonitor, ClaudeResponse, ResponseType, VoiceResponseParser
from .iterm_bridge import (
    send_text_to_iterm,
    send_text_without_enter,
    get_iterm_content,
    get_visible_content,
    is_iterm_running,
    activate_iterm,
)

__all__ = [
    # Version info
    "__version__",
    "__author__",
    "__license__",
    # Config
    "Config",
    "config",
    # Speech input
    "SpeechRecognizer",
    "RecognitionState",
    "RecognitionResult",
    # TTS output
    "TTSEngine",
    "list_macos_voices",
    # Output monitoring
    "OutputMonitor",
    "ClaudeResponse",
    "ResponseType",
    "VoiceResponseParser",
    # iTerm2 bridge
    "send_text_to_iterm",
    "send_text_without_enter",
    "get_iterm_content",
    "get_visible_content",
    "is_iterm_running",
    "activate_iterm",
]
