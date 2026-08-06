#!/usr/bin/env python
"""Entry point. `python crossrun.py ...` or `python -m framework.cli ...` both work."""

import sys

from framework.cli import main

if __name__ == "__main__":
    sys.exit(main())
