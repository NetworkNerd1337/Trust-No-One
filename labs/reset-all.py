#!/usr/bin/env python3
"""Reset the whole lab: undo every lab's break — and the
capstone's — so the portal code is back to its correct
state.

Run from the repo root:

    python labs/reset-all.py
"""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import repo_root

LABS = [
    ("labs", "01-first-login"),
    ("labs", "02-tokens-expiry"),
    ("labs", "03-roles-scopes"),
    ("labs", "04-secrets-vault"),
    ("labs", "05-service-auth"),
    ("labs", "06-sessions-logout"),
    ("capstone", None),
]


def main() -> None:
    root = repo_root()
    for parent, lab in LABS:
        if lab is None:
            path = root / "capstone" / "break_it.py"
            name = "capstone"
        else:
            path = root / parent / lab / "break_it.py"
            name = lab
        spec = importlib.util.spec_from_file_location(f"reset_{name}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.apply("fix", root)
    print("The portal code is back to its correct state.")


if __name__ == "__main__":
    main()
