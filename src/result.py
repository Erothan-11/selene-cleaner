# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/result.py
"""Outcome of processing one file."""
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class Result:
    source: Path
    output: Optional[Path]
    ok: bool
    problems: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)

    def summary(self):
        name = Path(self.source).name
        if self.ok:
            lines = [f"[OK]    {name} -> {self.output}"]
            lines += [f"        note: {n}" for n in self.notes]
            return "\n".join(lines)
        if self.output:
            lines = [f"[WARN]  {name} -> {self.output} (cleaning incomplete)"]
        else:
            lines = [f"[ERROR] {name}"]
        lines += [f"        - {p}" for p in self.problems]
        lines += [f"        note: {n}" for n in self.notes]
        return "\n".join(lines)
