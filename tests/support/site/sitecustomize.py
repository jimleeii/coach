"""Puts the test guard into a child started with plain ``python -m orchestrator``."""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import guard  # noqa: E402

guard.install()
