"""Small ANSI color helper with automatic terminal and NO_COLOR support."""

import os
import sys


class Colors:
    def __init__(self, enabled=None):
        self.enabled = (sys.stdout.isatty() and "NO_COLOR" not in os.environ
                        if enabled is None else bool(enabled))

    def paint(self, value, code):
        value = str(value)
        if not self.enabled:
            return value
        return f"\033[{code}m{value}\033[0m"

    def engine(self, running, starting):
        state = "STARTING" if starting else "RUNNING" if running else "OFF"
        color = "33" if starting else "32" if running else "90"
        return self.paint(state, color)

    def level(self, value):
        color = "31" if value >= 0.7 else "33" if value >= 0.35 else "36"
        return self.paint(value, color)
