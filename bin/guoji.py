#!/usr/bin/env python
"""Launcher so guoji can run from its checkout without installation."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from guoji.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
