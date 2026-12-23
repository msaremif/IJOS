#!/usr/bin/env python3
"""Install, check, update or remove IJOS: `python3 install.py --help`.

This file only starts the installer of the IJOS Agent, `Agents/ijos-agent/install.py`.
"""

import runpy
from pathlib import Path

if __name__ == "__main__":
    installer = Path(__file__).resolve().parent / "Agents" / "ijos-agent" / "install.py"
    runpy.run_path(str(installer), run_name="__main__")
