# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
Text-to-speech output module

Supports macOS say command and OpenAI TTS API fallback for long text.
"""

import subprocess
import asyncio
import tempfile
import os
from typing import Optional
from pathlib import Path

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False


class TTSEngine:
    """
    混合 TTS 引擎
    - 短文本 (< threshold) 使用 macOS say 命令
    - 长文本使用 OpenAI TTS API
    """

    def __init__(
        self,
        short_threshold: int = 100,
        macos_voice: str = "Tingting",
        openai_voice: str = "nova",
        openai_api_key: Optional[str] = None,
        azure_endpoint: Optional[str] = None,
        azure_api_key: Optional[str] = None,
    ):
        """
        初始化 TTS 引擎

        Args:
            short_threshold: 短文本阈值（字符数）
            macos_voice: macOS say 命令使用的声音
            openai_voice: OpenAI TTS 使用的声音 (alloy, echo, fable, onyx, nova, shimmer)
            openai_api_key: OpenAI API key
            azure_endpoint: Azure OpenAI TTS endpoint
            azure_api_key: Azure API key
        """
        self.short_threshold = short_threshold
        self.macos_voice = macos_voice
        self.openai_voice = openai_voice
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        self.azure_endpoint = azure_endpoint
        self.azure_api_key = azure_api_key

        # 缓存目录
        self._cache_dir = Path(tempfile.gettempdir()) / "voice_claude_tts"
        self._cache_dir.mkdir(exist_ok=True)

    def speak_macos(self, text: str, blocking: bool = True) -> bool:
        """
        使用 macOS say 命令朗读

        Args:
            text: 要朗读的文本
            blocking: 是否阻塞等待朗读完成

        Returns:
            是否成功
        """
        try:
            args = ["say", "-v", self.macos_voice, text]

            if blocking:
                result = subprocess.run(args, capture_output=True)
                return result.returncode == 0
            else:
                subprocess.Popen(args)
                return True
        except Exception as e:
            print(f"macOS TTS 失败: {e}")
            return False

    async def speak_openai(self, text: str) -> bool:
        """
        使用 OpenAI TTS API 朗读

        Args:
            text: 要朗读的文本

        Returns:
            是否成功
        """
        if not HAS_HTTPX:
            print("需要安装 httpx: pip install httpx")
            return False

        if not self.openai_api_key:
            print("未设置 OpenAI API key")
            return self.speak_macos(text)  # 回退到 macOS

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    "https://api.openai.com/v1/audio/speech",
                    headers={
                        "Authorization": f"Bearer {self.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "tts-1",
                        "input": text,
                        "voice": self.openai_voice,
                        "response_format": "mp3",
                    },
                )

                if response.status_code == 200:
                    # 保存音频文件
                    audio_file = self._cache_dir / "output.mp3"
                    audio_file.write_bytes(response.content)

                    # 播放音频
                    subprocess.run(["afplay", str(audio_file)], check=True)
                    return True
                else:
                    print(f"OpenAI TTS API 错误: {response.status_code}")
                    return self.speak_macos(text)  # 回退到 macOS

        except Exception as e:
            print(f"OpenAI TTS 失败: {e}")
            return self.speak_macos(text)  # 回退到 macOS

    async def speak_azure(self, text: str) -> bool:
        """
        使用 Azure OpenAI TTS API 朗读

        Args:
            text: 要朗读的文本

        Returns:
            是否成功
        """
        if not HAS_HTTPX:
            print("需要安装 httpx: pip install httpx")
            return False

        if not self.azure_endpoint or not self.azure_api_key:
            print("未设置 Azure TTS 配置")
            return await self.speak_openai(text)  # 回退到 OpenAI

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.azure_endpoint}/openai/deployments/tts-1/audio/speech?api-version=2024-02-15-preview",
                    headers={
                        "api-key": self.azure_api_key,
                        "Content-Type": "application/json",
                    },
                    json={
                        "input": text,
                        "voice": self.openai_voice,
                        "response_format": "mp3",
                    },
                )

                if response.status_code == 200:
                    audio_file = self._cache_dir / "output.mp3"
                    audio_file.write_bytes(response.content)
                    subprocess.run(["afplay", str(audio_file)], check=True)
                    return True
                else:
                    print(f"Azure TTS API 错误: {response.status_code}")
                    return await self.speak_openai(text)  # 回退

        except Exception as e:
            print(f"Azure TTS 失败: {e}")
            return await self.speak_openai(text)

    def speak(self, text: str, blocking: bool = True) -> bool:
        """
        朗读文本（同步版本）
        自动选择 macOS say 或 OpenAI TTS

        Args:
            text: 要朗读的文本
            blocking: 是否阻塞等待

        Returns:
            是否成功
        """
        if len(text) < self.short_threshold:
            return self.speak_macos(text, blocking)
        else:
            # 长文本使用 OpenAI（异步）
            return asyncio.get_event_loop().run_until_complete(
                self.speak_openai(text)
            )

    async def speak_async(self, text: str) -> bool:
        """
        朗读文本（异步版本）
        自动选择 macOS say 或 OpenAI TTS

        Args:
            text: 要朗读的文本

        Returns:
            是否成功
        """
        if len(text) < self.short_threshold:
            # 短文本用 macOS say
            return self.speak_macos(text)
        else:
            # 长文本用 OpenAI TTS
            return await self.speak_openai(text)

    def stop(self):
        """停止当前朗读"""
        try:
            # 杀掉所有 say 进程
            subprocess.run(["pkill", "say"], capture_output=True)
            # 杀掉所有 afplay 进程
            subprocess.run(["pkill", "afplay"], capture_output=True)
        except Exception:
            pass


def list_macos_voices() -> list[str]:
    """列出 macOS 可用的中文声音"""
    try:
        result = subprocess.run(
            ["say", "-v", "?"],
            capture_output=True,
            text=True,
        )

        voices = []
        for line in result.stdout.split("\n"):
            if "zh_" in line or "zh-" in line:
                parts = line.split()
                if parts:
                    voices.append(parts[0])

        return voices
    except Exception as e:
        print(f"获取声音列表失败: {e}")
        return []


# 测试函数
if __name__ == "__main__":
    print("测试 TTS 引擎...")

    # 列出中文声音
    print("\n可用的中文声音:")
    voices = list_macos_voices()
    for voice in voices:
        print(f"  - {voice}")

    # 测试 macOS TTS
    print("\n测试 macOS say...")
    engine = TTSEngine(macos_voice="Tingting")

    short_text = "你好，我是语音助手"
    print(f"短文本 ({len(short_text)} 字符): {short_text}")
    engine.speak_macos(short_text)

    print("\n✅ TTS 测试完成")
