# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/__main__.py
"""Allows `python -m src FILE...`."""
import sys

from .cli import main

sys.exit(main())
