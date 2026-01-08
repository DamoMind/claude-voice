# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
Speech input module

Records audio using sox and transcribes using whisper.cpp.
"""

import subprocess
import tempfile
import time
import threading
from pathlib import Path
from typing import Callable, Optional
from dataclasses import dataclass
from enum import Enum


class RecognitionState(Enum):
    """识别状态"""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    ERROR = "error"


@dataclass
class RecognitionResult:
    """识别结果"""
    text: str
    is_final: bool
    confidence: float = 1.0


class SpeechRecognizer:
    """
    macOS 语音识别器
    使用 sox 录音 + macOS 听写或 whisper
    """

    def __init__(
        self,
        language: str = "zh-CN",
        on_result: Optional[Callable[[RecognitionResult], None]] = None,
        on_state_change: Optional[Callable[[RecognitionState], None]] = None,
    ):
        self.language = language
        self.on_result = on_result
        self.on_state_change = on_state_change
        self.state = RecognitionState.IDLE

        self._recording_process: Optional[subprocess.Popen] = None
        self._audio_file = Path(tempfile.gettempdir()) / "voice_claude_recording.wav"
        self._stop_event = threading.Event()

    def _set_state(self, state: RecognitionState):
        """设置状态"""
        self.state = state
        if self.on_state_change:
            self.on_state_change(state)

    def request_authorization(self, callback: Optional[Callable[[bool], None]] = None):
        """请求权限（对于录音方式，检查麦克风）"""
        # 尝试录制一小段来测试权限
        try:
            test_file = Path(tempfile.gettempdir()) / "voice_claude_test.wav"
            result = subprocess.run(
                ["rec", "-q", "-r", "16000", "-c", "1", str(test_file), "trim", "0", "0.1"],
                capture_output=True,
                timeout=5,
            )
            test_file.unlink(missing_ok=True)

            if callback:
                callback(result.returncode == 0)
        except FileNotFoundError:
            print("需要安装 sox: brew install sox")
            if callback:
                callback(False)
        except Exception as e:
            print(f"权限检查失败: {e}")
            if callback:
                callback(False)

    def start_listening(self) -> bool:
        """开始录音"""
        if self.state == RecognitionState.LISTENING:
            return True

        self._stop_event.clear()
        self._set_state(RecognitionState.LISTENING)

        try:
            # 使用 sox/rec 录音
            # silence 1 0.1 1% - 开始时忽略短暂静音
            # silence 1 2.0 1% - 2秒静音后自动停止
            self._recording_process = subprocess.Popen(
                [
                    "rec", "-q",
                    "-r", "16000",  # 16kHz 采样率
                    "-c", "1",       # 单声道
                    str(self._audio_file),
                    "silence", "1", "0.1", "1%",  # 等待声音开始
                    # 不自动停止，让用户手动停止
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"🎤 开始录音... (PID: {self._recording_process.pid})")
            return True

        except FileNotFoundError:
            print("❌ 需要安装 sox: brew install sox")
            self._set_state(RecognitionState.ERROR)
            return False
        except Exception as e:
            print(f"❌ 启动录音失败: {e}")
            self._set_state(RecognitionState.ERROR)
            return False

    def stop_listening(self) -> Optional[str]:
        """停止录音并返回识别结果"""
        if self.state != RecognitionState.LISTENING:
            return None

        self._set_state(RecognitionState.PROCESSING)

        # 停止录音进程
        if self._recording_process:
            self._recording_process.terminate()
            try:
                self._recording_process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._recording_process.kill()
            self._recording_process = None

        print("⏹️ 录音已停止")

        # 检查音频文件
        if not self._audio_file.exists():
            print("❌ 没有录音文件")
            self._set_state(RecognitionState.IDLE)
            return None

        file_size = self._audio_file.stat().st_size
        print(f"📁 录音文件大小: {file_size} bytes")

        if file_size < 1000:  # 太小，可能没有有效录音
            print("❌ 录音太短")
            self._set_state(RecognitionState.IDLE)
            return None

        # 尝试语音识别
        text = self._recognize_audio()

        self._set_state(RecognitionState.IDLE)

        if text and self.on_result:
            self.on_result(RecognitionResult(text=text, is_final=True))

        return text

    def _recognize_audio(self) -> Optional[str]:
        """识别音频文件"""
        # 方法1: 尝试使用 whisper.cpp (如果安装了)
        text = self._recognize_with_whisper()
        if text:
            return text

        # 方法2: 使用 macOS 听写 API（通过 osascript）
        text = self._recognize_with_macos()
        if text:
            return text

        print("❌ 语音识别失败，请安装 whisper.cpp 或检查录音")
        return None

    def _recognize_with_whisper(self) -> Optional[str]:
        """使用 whisper.cpp 或 openai-whisper 识别"""
        # 方法1: 尝试 whisper.cpp (brew install whisper-cpp)
        text = self._try_whisper_cpp()
        if text:
            return text

        # 方法2: 尝试 openai-whisper (pip install openai-whisper)
        text = self._try_openai_whisper()
        if text:
            return text

        return None

    def _try_whisper_cpp(self) -> Optional[str]:
        """使用 whisper.cpp 识别"""
        try:
            # 检查 whisper-cli 是否可用 (brew install whisper-cpp 安装的命令名)
            result = subprocess.run(["which", "whisper-cli"], capture_output=True)
            if result.returncode != 0:
                return None

            # whisper.cpp 需要模型文件，检查常见位置
            model_paths = [
                Path.home() / ".cache/whisper/ggml-base.bin",
                Path.home() / ".local/share/whisper/ggml-base.bin",
                Path("/opt/homebrew/share/whisper-cpp/models/ggml-base.bin"),
                Path("/usr/local/share/whisper-cpp/models/ggml-base.bin"),
            ]

            model_path = None
            for p in model_paths:
                if p.exists():
                    model_path = p
                    break

            if not model_path:
                print("💡 需要下载 whisper 模型:")
                print("   curl -L https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin -o ~/.cache/whisper/ggml-base.bin")
                return None

            print("🔄 使用 whisper.cpp 识别...")
            result = subprocess.run(
                [
                    "whisper-cli",
                    "-m", str(model_path),
                    "-l", self.language.split("-")[0],  # zh
                    "-f", str(self._audio_file),
                    "-nt",  # no timestamps
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0:
                # whisper-cli 输出到 stdout
                text = result.stdout.strip()
                # 清理输出（去掉可能的前缀和时间戳行）
                lines = []
                for line in text.split('\n'):
                    line = line.strip()
                    if line and not line.startswith('[') and not line.startswith('whisper_'):
                        lines.append(line)
                return ' '.join(lines) if lines else None

        except FileNotFoundError:
            pass
        except subprocess.TimeoutExpired:
            print("whisper.cpp 识别超时")
        except Exception as e:
            print(f"whisper.cpp 识别失败: {e}")

        return None

    def _try_openai_whisper(self) -> Optional[str]:
        """使用 openai-whisper 识别"""
        try:
            result = subprocess.run(["which", "whisper"], capture_output=True)
            if result.returncode != 0:
                return None

            print("🔄 使用 openai-whisper 识别...")
            result = subprocess.run(
                [
                    "whisper",
                    str(self._audio_file),
                    "--language", self.language.split("-")[0],
                    "--output_format", "txt",
                    "--output_dir", str(self._audio_file.parent),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0:
                txt_file = self._audio_file.with_suffix(".txt")
                if txt_file.exists():
                    text = txt_file.read_text().strip()
                    txt_file.unlink()
                    return text

        except Exception as e:
            print(f"openai-whisper 识别失败: {e}")

        return None

    def _recognize_with_macos(self) -> Optional[str]:
        """
        尝试使用 macOS 系统方式识别
        注意：这需要用户启用听写功能
        """
        # macOS 没有直接的命令行语音识别
        # 这里提供一个提示
        print("💡 提示: 可以安装 whisper.cpp 获得更好的离线识别:")
        print("   brew install openai-whisper")
        return None

    def is_listening(self) -> bool:
        """是否正在监听"""
        return self.state == RecognitionState.LISTENING


# 测试
if __name__ == "__main__":
    print("测试语音识别...")
    print("说话后按 Ctrl+C 停止\n")

    recognizer = SpeechRecognizer(language="zh-CN")

    def on_auth(ok):
        if ok:
            print("✅ 麦克风权限正常")
            recognizer.start_listening()
        else:
            print("❌ 需要麦克风权限或安装 sox")

    recognizer.request_authorization(on_auth)

    try:
        time.sleep(5)  # 录音 5 秒
    except KeyboardInterrupt:
        pass

    text = recognizer.stop_listening()
    print(f"\n识别结果: {text}")
