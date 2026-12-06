#!/usr/bin/env python3
"""The portal's data: who works here, and what is announced.

Gatehouse is a staff portal, so the thing it protects is an
employee directory and an announcements board — small,
boring, and exactly the kind of internal data that gets
leaked when auth is sloppy. The data lives in
data/seed.json; the store is just a read of it. The labs
never break the store — they break the auth in front of it.
"""

import json
from pathlib import Path

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "seed.json"


class Directory:
    """The employee directory and the announcements board."""

    def __init__(self, seed_path: Path | None = None):
        data = json.loads((seed_path or SEED_PATH).read_text(encoding="utf-8"))
        self.employees = data["employees"]
        self.announcements = data["announcements"]

    def list_employees(self) -> list[dict]:
        return [dict(e) for e in self.employees]

    def get_employee(self, employee_id: str) -> dict | None:
        for employee in self.employees:
            if employee["id"] == employee_id:
                return dict(employee)
        return None

    def list_announcements(self) -> list[dict]:
        return [dict(a) for a in self.announcements]
