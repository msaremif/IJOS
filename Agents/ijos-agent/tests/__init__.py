"""Tests of the IJOS Agent: synthetic repositories and projects only.

Run from the repository root:

    python3 -m unittest discover -s Agents/ijos-agent/tests -t Agents/ijos-agent

Bytecode caching is switched off here for the rest of the test process, so a test run
writes nothing into the repository except Python's own cache of this one file, which
git ignores (`python3 -B` avoids that too).
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True
