# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
iTerm2 output monitor module

Monitors Claude Code output and detects when user response is needed.
Detects questions, choices, and input prompts for auto mode.
"""

import re
import time
import threading
from typing import Callable, Optional, List
from dataclasses import dataclass
from enum import Enum

from .iterm_bridge import get_iterm_content, get_visible_content


class ResponseType(Enum):
    """Claude Code 响应类型"""
    NORMAL = "normal"           # 普通输出
    QUESTION = "question"       # 问题（需要 yes/no）
    CHOICE = "choice"           # 选择题（需要选 1/2/3）
    WAITING = "waiting"         # 等待用户输入
    COMPLETE = "complete"       # 执行完成


@dataclass
class ClaudeResponse:
    """Claude Code 响应"""
    text: str
    response_type: ResponseType
    options: Optional[List[str]] = None  # 选项列表（用于选择题）


class OutputMonitor:
    """
    监控 iTerm2 输出
    检测 Claude Code 的响应并通知回调
    """

    def __init__(
        self,
        on_response: Optional[Callable[[ClaudeResponse], None]] = None,
        poll_interval: float = 0.5,
    ):
        """
        初始化监控器

        Args:
            on_response: 检测到响应时的回调
            poll_interval: 轮询间隔（秒）
        """
        self.on_response = on_response
        self.poll_interval = poll_interval

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_content = ""
        self._last_content_hash = ""
        self._stable_count = 0  # 内容稳定计数

        # Claude Code 特征模式
        self._patterns = {
            # 问题模式 (yes/no)
            "question": [
                r"\?\s*\(y/n\)",
                r"\?\s*\[y/n\]",
                r"\?\s*\(yes/no\)",
                r"Do you want to",
                r"Would you like to",
                r"Should I",
                r"Can I",
                r"May I",
                r"是否",
                r"要不要",
                r"确认",
            ],
            # 选择题模式
            "choice": [
                r"^\s*\d+\.\s+",  # 1. 选项
                r"^\s*\[\d+\]",   # [1] 选项
                r"Select.*:",
                r"Choose.*:",
                r"请选择",
                r"选项",
            ],
            # 等待输入模式
            "waiting": [
                r"Enter.*:",
                r"Input.*:",
                r"Type.*:",
                r"Press.*continue",
                r"请输入",
                r">>>",
                r"❯",
            ],
            # 完成模式
            "complete": [
                r"Done\.?$",
                r"Complete\.?$",
                r"Finished\.?$",
                r"Success\.?$",
                r"✓",
                r"✅",
                r"完成",
                r"成功",
            ],
        }

    def start(self):
        """开始监控"""
        if self._running:
            return

        self._running = True
        self._last_content = get_visible_content() or ""
        self._last_content_hash = hash(self._last_content)

        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        print("📡 输出监控已启动")

    def stop(self):
        """停止监控"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        print("📡 输出监控已停止")

    def _monitor_loop(self):
        """监控循环"""
        while self._running:
            try:
                content = get_visible_content() or ""
                content_hash = hash(content)

                if content_hash != self._last_content_hash:
                    # 内容有变化
                    self._stable_count = 0
                    new_content = self._get_new_content(content)

                    if new_content:
                        self._last_content = content
                        self._last_content_hash = content_hash

                else:
                    # 内容稳定
                    self._stable_count += 1

                    # 稳定 3 次后（1.5秒），分析内容
                    if self._stable_count == 3:
                        new_content = self._get_new_content(content)
                        if new_content and self.on_response:
                            response = self._analyze_content(new_content)
                            if response:
                                self.on_response(response)

                        self._last_content = content
                        self._last_content_hash = content_hash

            except Exception as e:
                print(f"监控错误: {e}")

            time.sleep(self.poll_interval)

    def _get_new_content(self, current: str) -> str:
        """获取新增内容"""
        if not self._last_content:
            return current

        # 找到最后一个共同行
        last_lines = self._last_content.split("\n")
        current_lines = current.split("\n")

        # 简单方法：返回新增的行
        if len(current_lines) > len(last_lines):
            # 检查是否真的是追加
            common_len = min(len(last_lines), len(current_lines))
            for i in range(common_len):
                if last_lines[-(common_len-i):] == current_lines[:common_len-i]:
                    return "\n".join(current_lines[common_len-i:])

        # 返回最后几行作为新内容
        return "\n".join(current_lines[-20:])

    def _analyze_content(self, content: str) -> Optional[ClaudeResponse]:
        """分析内容类型"""
        lines = content.strip().split("\n")
        if not lines:
            return None

        # 检查问题模式
        for pattern in self._patterns["question"]:
            if re.search(pattern, content, re.IGNORECASE):
                return ClaudeResponse(
                    text=content,
                    response_type=ResponseType.QUESTION,
                )

        # 检查选择题模式
        options = []
        for line in lines:
            for pattern in self._patterns["choice"]:
                if re.match(pattern, line.strip()):
                    options.append(line.strip())
                    break

        if len(options) >= 2:
            return ClaudeResponse(
                text=content,
                response_type=ResponseType.CHOICE,
                options=options,
            )

        # 检查等待输入模式
        for pattern in self._patterns["waiting"]:
            if re.search(pattern, content):
                return ClaudeResponse(
                    text=content,
                    response_type=ResponseType.WAITING,
                )

        # 检查完成模式
        for pattern in self._patterns["complete"]:
            if re.search(pattern, lines[-1] if lines else ""):
                return ClaudeResponse(
                    text=content,
                    response_type=ResponseType.COMPLETE,
                )

        # 普通输出
        return ClaudeResponse(
            text=content,
            response_type=ResponseType.NORMAL,
        )

    def get_latest_output(self, lines: int = 50) -> str:
        """获取最新输出"""
        content = get_visible_content() or ""
        content_lines = content.split("\n")
        return "\n".join(content_lines[-lines:])

    def force_check(self) -> Optional[ClaudeResponse]:
        """强制检查当前输出"""
        content = get_visible_content() or ""
        new_content = self._get_new_content(content)
        if new_content:
            return self._analyze_content(new_content)
        return None


class VoiceResponseParser:
    """
    解析语音输入，转换为 Claude Code 可理解的响应
    """

    # 肯定词
    YES_WORDS = [
        "yes", "yeah", "yep", "ok", "okay", "sure", "confirm",
        "是", "是的", "好", "好的", "确认", "可以", "行", "对",
        "嗯", "同意", "没问题",
    ]

    # 否定词
    NO_WORDS = [
        "no", "nope", "cancel", "deny", "reject",
        "不", "不是", "不行", "不要", "取消", "拒绝", "否",
    ]

    # 数字映射
    NUMBER_MAP = {
        "一": "1", "二": "2", "三": "3", "四": "4", "五": "5",
        "六": "6", "七": "7", "八": "8", "九": "9", "十": "10",
        "first": "1", "second": "2", "third": "3", "fourth": "4", "fifth": "5",
        "第一": "1", "第二": "2", "第三": "3", "第四": "4", "第五": "5",
        "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    }

    @classmethod
    def parse(cls, text: str, response_type: ResponseType) -> str:
        """
        解析语音输入

        Args:
            text: 语音识别文本
            response_type: 期望的响应类型

        Returns:
            转换后的命令文本
        """
        text = text.lower().strip()

        if response_type == ResponseType.QUESTION:
            # yes/no 问题
            for word in cls.YES_WORDS:
                if word in text:
                    return "y"
            for word in cls.NO_WORDS:
                if word in text:
                    return "n"

        elif response_type == ResponseType.CHOICE:
            # 选择题
            # 直接检查数字
            for char in text:
                if char.isdigit():
                    return char

            # 检查中文数字
            for word, num in cls.NUMBER_MAP.items():
                if word in text:
                    return num

        # 默认返回原文
        return text


# 测试
if __name__ == "__main__":
    print("测试输出监控...")

    def on_response(response: ClaudeResponse):
        print(f"\n检测到响应:")
        print(f"  类型: {response.response_type.value}")
        print(f"  内容: {response.text[:100]}...")
        if response.options:
            print(f"  选项: {response.options}")

    monitor = OutputMonitor(on_response=on_response)
    monitor.start()

    print("监控中... 按 Ctrl+C 停止")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop()
        print("\n已停止")
