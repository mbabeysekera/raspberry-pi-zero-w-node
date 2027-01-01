#!/usr/bin/env python3
"""Shortcut for the test card: "python3 hello.py", or "python3 hello.py --scan"."""

import sys

from tftstats.__main__ import main

if __name__ == "__main__":
    args = sys.argv[1:]
    mode = "scan" if "--scan" in args else "hello"
    main([mode, *(a for a in args if a != "--scan")])
