# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
iTerm2 bridge module

Uses AppleScript to communicate with iTerm2 for sending text
and reading terminal content.
"""

import subprocess
from typing import Optional


def run_applescript(script: str) -> Optional[str]:
    """执行 AppleScript 并返回结果"""
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            print(f"AppleScript 错误: {result.stderr}")
            return None
    except subprocess.TimeoutExpired:
        print("AppleScript 执行超时")
        return None
    except Exception as e:
        print(f"AppleScript 执行失败: {e}")
        return None


def send_text_to_iterm(text: str) -> bool:
    """
    发送文字到 iTerm2 当前会话

    Args:
        text: 要发送的文字

    Returns:
        是否发送成功
    """
    # 转义特殊字符
    escaped_text = text.replace("\\", "\\\\").replace('"', '\\"')

    script = f'''
    tell application "iTerm2"
        tell current session of current window
            write text "{escaped_text}"
        end tell
    end tell
    '''

    result = run_applescript(script)
    return result is not None


def send_text_without_enter(text: str) -> bool:
    """
    发送文字到 iTerm2 但不按回车
    用于让用户预览后再确认发送

    Args:
        text: 要发送的文字

    Returns:
        是否发送成功
    """
    # 转义特殊字符
    escaped_text = text.replace("\\", "\\\\").replace('"', '\\"')

    script = f'''
    tell application "iTerm2"
        tell current session of current window
            write text "{escaped_text}" newline no
        end tell
    end tell
    '''

    result = run_applescript(script)
    return result is not None


def get_iterm_content(lines: int = 100) -> Optional[str]:
    """
    获取 iTerm2 当前会话的最近内容

    Args:
        lines: 获取的行数

    Returns:
        终端内容文本
    """
    script = f'''
    tell application "iTerm2"
        tell current session of current window
            set theContent to contents
            return theContent
        end tell
    end tell
    '''

    return run_applescript(script)


def get_visible_content() -> Optional[str]:
    """
    获取 iTerm2 当前可见的内容
    """
    script = '''
    tell application "iTerm2"
        tell current session of current window
            set theText to text
            return theText
        end tell
    end tell
    '''

    return run_applescript(script)


def is_iterm_running() -> bool:
    """检查 iTerm2 是否在运行"""
    script = '''
    tell application "System Events"
        return exists (processes where name is "iTerm2")
    end tell
    '''

    result = run_applescript(script)
    return result == "true"


def activate_iterm() -> bool:
    """激活 iTerm2 窗口"""
    script = '''
    tell application "iTerm2"
        activate
    end tell
    '''

    result = run_applescript(script)
    return result is not None


def get_iterm_selection() -> Optional[str]:
    """获取 iTerm2 中选中的文本"""
    script = '''
    tell application "iTerm2"
        tell current session of current window
            set selectedText to selected text
            return selectedText
        end tell
    end tell
    '''

    return run_applescript(script)


# 测试函数
if __name__ == "__main__":
    print("测试 iTerm2 连接...")

    if is_iterm_running():
        print("✅ iTerm2 正在运行")

        print("\n获取当前终端内容...")
        content = get_visible_content()
        if content:
            # 只显示最后几行
            lines = content.split("\n")[-5:]
            print("最后 5 行:")
            for line in lines:
                print(f"  {line}")

        print("\n测试发送文字...")
        success = send_text_without_enter("# 这是 voice-claude 测试")
        if success:
            print("✅ 文字已发送（未按回车）")
        else:
            print("❌ 发送失败")
    else:
        print("❌ iTerm2 未运行")
