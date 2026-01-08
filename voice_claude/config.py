# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
Configuration management module

Handles loading and saving user configuration from ~/.voice-claude/config.json
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
import json


@dataclass
class Config:
    """voice-claude 配置"""

    # 快捷键配置
    hotkey: str = "ctrl+shift+v"

    # 语音识别配置
    speech_language: str = "zh-CN"  # 语音识别语言
    speech_timeout: float = 5.0  # 静音多久后停止录音（秒）

    # TTS 配置
    tts_voice: str = "Tingting"  # macOS say 命令使用的声音
    tts_short_threshold: int = 100  # 短文本阈值（字符数），小于此值用 macOS say
    tts_enabled: bool = True  # 是否启用 TTS

    # OpenAI TTS 配置（用于长文本）
    openai_tts_voice: str = "nova"  # OpenAI TTS 声音
    openai_api_key: Optional[str] = None  # OpenAI API key

    # Azure OpenAI TTS 配置
    azure_tts_endpoint: Optional[str] = None
    azure_tts_api_key: Optional[str] = None

    # iTerm2 配置
    iterm_app: str = "iTerm2"  # 终端应用名称

    # 文件路径
    config_dir: Path = field(default_factory=lambda: Path.home() / ".voice-claude")

    def __post_init__(self):
        """初始化后处理"""
        self.config_dir.mkdir(exist_ok=True)

        # 从环境变量读取 API keys
        if not self.openai_api_key:
            self.openai_api_key = os.getenv("OPENAI_API_KEY")
        if not self.azure_tts_api_key:
            self.azure_tts_api_key = os.getenv("AZURE_OPENAI_API_KEY")
        if not self.azure_tts_endpoint:
            self.azure_tts_endpoint = os.getenv("AZURE_TTS_ENDPOINT")

    @property
    def config_file(self) -> Path:
        return self.config_dir / "config.json"

    def save(self):
        """保存配置到文件"""
        data = {
            "hotkey": self.hotkey,
            "speech_language": self.speech_language,
            "speech_timeout": self.speech_timeout,
            "tts_voice": self.tts_voice,
            "tts_short_threshold": self.tts_short_threshold,
            "tts_enabled": self.tts_enabled,
            "openai_tts_voice": self.openai_tts_voice,
            "iterm_app": self.iterm_app,
        }
        with open(self.config_file, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    @classmethod
    def load(cls) -> "Config":
        """从文件加载配置"""
        config = cls()
        if config.config_file.exists():
            try:
                with open(config.config_file) as f:
                    data = json.load(f)
                for key, value in data.items():
                    if hasattr(config, key):
                        setattr(config, key, value)
            except Exception as e:
                print(f"加载配置失败: {e}")
        return config


# 全局配置实例
config = Config.load()
