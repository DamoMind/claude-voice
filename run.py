#!/usr/bin/env python3
# Copyright 2025 voice-claude contributors
# SPDX-License-Identifier: Apache-2.0
"""
voice-claude startup script

Alternative entry point: python run.py
"""

import sys
import os

# Add project directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from voice_claude.app import main

if __name__ == "__main__":
    main()
