"""Test helper: load the lab module under test (solution by default, your starter with LAB_TARGET=starter).

    # in labs/<lab>/test_lab.py
    from labs_common.testing import load_target
    lab = load_target(__file__)

    LAB_TARGET=starter pytest course/D01-agent-architecture/labs/lab01_react_loop   # grade your work
    pytest course                                                                  # verify all reference solutions
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType


def load_target(test_file: str, default: str = "solution") -> ModuleType:
    lab_dir = Path(test_file).resolve().parent
    target = os.getenv("LAB_TARGET", default)
    path = lab_dir / f"{target}.py"
    if not path.exists():
        raise FileNotFoundError(path)
    name = f"lab_{lab_dir.parent.parent.name}_{lab_dir.name}_{target}".replace("-", "_")
    if str(lab_dir) not in sys.path:
        sys.path.insert(0, str(lab_dir))  # lets a lab import its own helper modules
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod
