# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
voice-claude main application

Menu bar app with global hotkeys, voice interaction, and auto-listen mode.
"""

import sys
import threading
import time
from typing import Optional

try:
    import rumps
    HAS_RUMPS = True
except ImportError:
    HAS_RUMPS = False
    print("警告: rumps 未安装，菜单栏功能不可用")

try:
    from pynput import keyboard
    HAS_PYNPUT = True
except ImportError:
    HAS_PYNPUT = False
    print("警告: pynput 未安装，快捷键功能不可用")

from .config import config
from .iterm_bridge import send_text_to_iterm, send_text_without_enter, is_iterm_running, activate_iterm
from .speech_input import SpeechRecognizer, RecognitionState, RecognitionResult
from .tts_output import TTSEngine
from .output_monitor import OutputMonitor, ClaudeResponse, ResponseType, VoiceResponseParser


class InteractionMode:
    """交互模式"""
    MANUAL = "manual"           # 手动模式：按快捷键触发
    AUTO = "auto"               # 自动模式：持续监听和响应
    WAITING_RESPONSE = "waiting"  # 等待用户语音响应


class VoiceClaudeApp:
    """
    voice-claude 主应用
    支持手动模式和自动交互模式
    """

    def __init__(self):
        self.config = config
        self.is_recording = False
        self.last_text = ""
        self.mode = InteractionMode.MANUAL

        # 当前等待的响应类型（用于解析语音）
        self._expected_response_type: Optional[ResponseType] = None

        # 语音识别器
        self.speech_recognizer = SpeechRecognizer(
            language=config.speech_language,
            on_result=self._on_recognition_result,
            on_state_change=self._on_state_change,
        )

        # TTS 引擎
        self.tts_engine = TTSEngine(
            short_threshold=config.tts_short_threshold,
            macos_voice=config.tts_voice,
            openai_voice=config.openai_tts_voice,
            openai_api_key=config.openai_api_key,
        )

        # 输出监控器
        self.output_monitor = OutputMonitor(
            on_response=self._on_claude_response,
            poll_interval=0.5,
        )

        # 快捷键监听器
        self._keyboard_listener: Optional[keyboard.Listener] = None

        # 状态回调
        self._on_status_change = None

        # 自动模式设置
        self.auto_read_enabled = True      # 自动朗读 Claude 输出
        self.auto_listen_enabled = True    # 检测到问题后自动开始录音
        self.read_all_output = False       # 是否朗读所有输出（否则只朗读问题）

    def _on_recognition_result(self, result: RecognitionResult):
        """语音识别结果回调"""
        self.last_text = result.text
        print(f"识别: {result.text} (final={result.is_final})")

        if result.is_final:
            self.is_recording = False
            self._update_status("空闲")

    def _on_state_change(self, state: RecognitionState):
        """语音识别状态变化回调"""
        status_map = {
            RecognitionState.IDLE: "空闲",
            RecognitionState.LISTENING: "正在录音...",
            RecognitionState.PROCESSING: "处理中...",
            RecognitionState.ERROR: "错误",
        }
        self._update_status(status_map.get(state, "未知"))

    def _update_status(self, status: str):
        """更新状态"""
        print(f"状态: {status}")
        if self._on_status_change:
            self._on_status_change(status)

    def _on_claude_response(self, response: ClaudeResponse):
        """
        Claude Code 响应回调
        在自动模式下处理 Claude 的输出
        """
        if self.mode != InteractionMode.AUTO:
            return

        print(f"\n📨 Claude 响应 [{response.response_type.value}]")

        # 根据响应类型处理
        if response.response_type == ResponseType.QUESTION:
            # 问题：朗读并等待 yes/no
            print("   检测到问题，等待语音回答...")
            text_to_read = self._extract_question(response.text)
            self._speak_and_listen(text_to_read, ResponseType.QUESTION)

        elif response.response_type == ResponseType.CHOICE:
            # 选择题：朗读选项并等待选择
            print("   检测到选择题，等待语音选择...")
            text_to_read = self._format_choices(response.text, response.options)
            self._speak_and_listen(text_to_read, ResponseType.CHOICE)

        elif response.response_type == ResponseType.WAITING:
            # 等待输入：提示用户
            print("   等待输入...")
            if self.auto_listen_enabled:
                self.tts_engine.speak_macos("请说话")
                time.sleep(0.5)
                self._start_auto_recording(ResponseType.WAITING)

        elif response.response_type == ResponseType.COMPLETE:
            # 完成：朗读完成信息
            if self.auto_read_enabled:
                self.tts_engine.speak_macos("完成")

        else:
            # 普通输出：根据设置决定是否朗读
            if self.read_all_output and self.auto_read_enabled:
                # 只朗读最后几行
                lines = response.text.strip().split("\n")[-3:]
                text_to_read = " ".join(lines)
                if len(text_to_read) > 200:
                    text_to_read = text_to_read[:200] + "..."
                self.tts_engine.speak_macos(text_to_read)

    def _extract_question(self, text: str) -> str:
        """提取问题文本（最后一个问句）"""
        lines = text.strip().split("\n")
        # 找最后一个包含 ? 的行
        for line in reversed(lines):
            if "?" in line or "？" in line:
                return line.strip()
        # 否则返回最后一行
        return lines[-1].strip() if lines else text

    def _format_choices(self, text: str, options: Optional[list]) -> str:
        """格式化选择题用于朗读"""
        if options:
            return "请选择: " + ", ".join(
                f"第{i+1}个, {opt}" for i, opt in enumerate(options[:5])
            )
        return "请做出选择"

    def _speak_and_listen(self, text: str, response_type: ResponseType):
        """朗读后自动开始录音"""
        if self.auto_read_enabled:
            self.tts_engine.speak_macos(text)
            time.sleep(0.3)

        if self.auto_listen_enabled:
            self._start_auto_recording(response_type)

    def _start_auto_recording(self, response_type: ResponseType):
        """开始自动录音（等待响应模式）"""
        self._expected_response_type = response_type
        self.mode = InteractionMode.WAITING_RESPONSE
        self.start_recording()

    def toggle_recording(self):
        """切换录音状态"""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()

    def toggle_auto_mode(self):
        """切换自动模式"""
        if self.mode == InteractionMode.AUTO:
            self.mode = InteractionMode.MANUAL
            self.output_monitor.stop()
            self.tts_engine.speak_macos("自动模式已关闭")
            print("🔴 自动模式已关闭")
        else:
            self.mode = InteractionMode.AUTO
            self.output_monitor.start()
            self.tts_engine.speak_macos("自动模式已开启")
            print("🟢 自动模式已开启")

    def start_recording(self):
        """开始录音"""
        if self.is_recording:
            return

        print("开始录音...")
        self.is_recording = True
        self._update_status("正在录音...")

        # 请求权限并开始识别
        def on_auth(authorized):
            if authorized:
                self.speech_recognizer.start_listening()
            else:
                print("未获得语音识别权限")
                self.is_recording = False
                self._update_status("需要权限")

        self.speech_recognizer.request_authorization(on_auth)

    def stop_recording(self):
        """停止录音"""
        if not self.is_recording:
            return

        print("停止录音...")
        self._update_status("处理中...")

        text = self.speech_recognizer.stop_listening()
        self.is_recording = False

        if text:
            print(f"识别结果: {text}")

            # 如果在等待响应模式，解析语音
            if self.mode == InteractionMode.WAITING_RESPONSE and self._expected_response_type:
                parsed = VoiceResponseParser.parse(text, self._expected_response_type)
                print(f"解析结果: {parsed}")
                text = parsed
                # 恢复自动模式
                self.mode = InteractionMode.AUTO
                self._expected_response_type = None

            self.send_to_iterm(text)
        else:
            print("未识别到文字")
            self._update_status("空闲")

            # 恢复自动模式
            if self.mode == InteractionMode.WAITING_RESPONSE:
                self.mode = InteractionMode.AUTO

    def send_to_iterm(self, text: str):
        """发送文字到 iTerm2"""
        if not is_iterm_running():
            print("iTerm2 未运行")
            self.tts_engine.speak_macos("iTerm2 未运行")
            return

        # 激活 iTerm2
        activate_iterm()
        time.sleep(0.1)

        # 发送文字
        success = send_text_to_iterm(text)
        if success:
            print(f"已发送: {text}")
            self._update_status("已发送")
        else:
            print("发送失败")
            self._update_status("发送失败")

        time.sleep(0.5)
        self._update_status("空闲" if self.mode == InteractionMode.MANUAL else "自动监听")

    def setup_hotkey(self):
        """设置全局快捷键"""
        if not HAS_PYNPUT:
            print("pynput 未安装，无法设置快捷键")
            return

        # 使用 Listener 代替 GlobalHotKeys（后者在 macOS 上有 bug）
        self._pressed_keys = set()

        # Ctrl+Shift+V: 录音
        # Ctrl+Shift+A: 切换自动模式
        self._hotkey_record = {keyboard.Key.ctrl, keyboard.Key.shift}
        self._hotkey_char_record = 'v'
        self._hotkey_char_auto = 'a'

        def on_press(key):
            try:
                # 检查修饰键
                if key in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                    self._pressed_keys.add(keyboard.Key.ctrl)
                elif key in (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r):
                    self._pressed_keys.add(keyboard.Key.shift)
                elif hasattr(key, 'char') and key.char:
                    # 检查是否按下了所有修饰键
                    if self._hotkey_record.issubset(self._pressed_keys):
                        if key.char == self._hotkey_char_record:
                            self.toggle_recording()
                        elif key.char == self._hotkey_char_auto:
                            self.toggle_auto_mode()
            except Exception as e:
                print(f"快捷键错误: {e}")

        def on_release(key):
            try:
                if key in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
                    self._pressed_keys.discard(keyboard.Key.ctrl)
                elif key in (keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r):
                    self._pressed_keys.discard(keyboard.Key.shift)
            except Exception:
                pass

        print(f"快捷键:")
        print(f"  ⌃⇧V (Ctrl+Shift+V): 开始/停止录音")
        print(f"  ⌃⇧A (Ctrl+Shift+A): 切换自动模式")

        self._keyboard_listener = keyboard.Listener(
            on_press=on_press,
            on_release=on_release
        )
        self._keyboard_listener.start()
        print("快捷键监听已启动")

    def stop_hotkey(self):
        """停止快捷键监听"""
        if self._keyboard_listener:
            self._keyboard_listener.stop()
            self._keyboard_listener = None

    def run(self):
        """运行应用"""
        print("=" * 50)
        print("  voice-claude 启动")
        print("=" * 50)
        print(f"语言: {self.config.speech_language}")
        print(f"TTS 声音: {self.config.tts_voice}")
        print("=" * 50)

        # 设置快捷键
        self.setup_hotkey()

        print("\n快捷键:")
        print("  Ctrl+Shift+V: 开始/停止录音")
        print("  Ctrl+Shift+A: 切换自动模式 (自动朗读 Claude 回复)")
        print("\n按 Ctrl+C 退出\n")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n正在退出...")
            self.output_monitor.stop()
            self.stop_hotkey()


if HAS_RUMPS:
    class VoiceClaudeMenuBar(rumps.App):
        """
        菜单栏应用
        """

        def __init__(self):
            super().__init__("voice-claude", "🎤")

            # 主应用逻辑
            self.app = VoiceClaudeApp()
            self.app._on_status_change = self._update_title

            # 菜单项
            self.menu = [
                rumps.MenuItem("开始录音 (⌃⇧V)", callback=self.toggle_recording),
                rumps.MenuItem("自动模式 (⌃⇧A)", callback=self.toggle_auto_mode),
                None,  # 分隔线
                rumps.MenuItem("设置...", callback=self.open_settings),
                None,
                rumps.MenuItem("关于", callback=self.show_about),
            ]

        def _update_title(self, status: str):
            """更新菜单栏标题"""
            if "录音" in status:
                self.title = "🔴"
            elif "处理" in status:
                self.title = "⏳"
            elif "错误" in status:
                self.title = "❌"
            elif "自动" in status:
                self.title = "🤖"
            else:
                self.title = "🎤"

        @rumps.clicked("开始录音 (⌃⇧V)")
        def toggle_recording(self, _):
            """切换录音"""
            self.app.toggle_recording()

            # 更新菜单项文字
            if self.app.is_recording:
                self.menu["开始录音 (⌃⇧V)"].title = "停止录音 (⌃⇧V)"
            else:
                try:
                    self.menu["停止录音 (⌃⇧V)"].title = "开始录音 (⌃⇧V)"
                except KeyError:
                    pass

        @rumps.clicked("自动模式 (⌃⇧A)")
        def toggle_auto_mode(self, _):
            """切换自动模式"""
            self.app.toggle_auto_mode()

            # 更新菜单项
            if self.app.mode == InteractionMode.AUTO:
                self.menu["自动模式 (⌃⇧A)"].title = "✓ 自动模式 (⌃⇧A)"
            else:
                self.menu["✓ 自动模式 (⌃⇧A)"].title = "自动模式 (⌃⇧A)"

        @rumps.clicked("设置...")
        def open_settings(self, _):
            """打开设置"""
            rumps.alert(
                "设置",
                f"快捷键: {self.app.config.hotkey}\n"
                f"语言: {self.app.config.speech_language}\n"
                f"TTS 声音: {self.app.config.tts_voice}\n"
                f"\n自动模式: {self.app.mode}",
            )

        @rumps.clicked("关于")
        def show_about(self, _):
            """显示关于"""
            rumps.alert(
                "voice-claude",
                "用语音与 iTerm2 中的 Claude Code 交互\n\n"
                "快捷键:\n"
                "  ⌃⇧V: 开始/停止录音\n"
                "  ⌃⇧A: 切换自动模式\n\n"
                "自动模式下，Claude 的回复会被朗读，\n"
                "问题会自动等待语音回答。\n\n"
                "v0.2.0",
            )

        def run(self):
            """运行菜单栏应用"""
            # 设置快捷键
            self.app.setup_hotkey()

            # 运行 rumps
            super().run()


def main():
    """主入口"""
    if HAS_RUMPS and "--no-menubar" not in sys.argv:
        # 运行菜单栏应用
        app = VoiceClaudeMenuBar()
        app.run()
    else:
        # 运行命令行版本
        app = VoiceClaudeApp()
        app.run()


if __name__ == "__main__":
    main()
