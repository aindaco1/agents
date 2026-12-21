#!/usr/bin/env python3
"""Run under the chosen installed Hermes Python, inside the pilot OS guard.

Usage: python -I pilot_hermes_probe.py /absolute/hermes-source
Creates/opens only the synthetic home's actual Hermes store. No model call,
gateway startup, dependency provisioning, copied user content, or fake path probe.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from hermes_constants import get_hermes_home, get_default_hermes_root, get_config_path, get_skills_dir


def probe_store():
    try:
        from persistence_assembly import open_persistence, profile_scope, store_location
    except ModuleNotFoundError as exc:
        if exc.name != "persistence_assembly":
            raise
        # Older Hermes releases expose the open SQLite path directly.
        from hermes_state import SessionDB
        db = SessionDB()
        try:
            return Path(db.db_path).resolve(strict=True)
        finally:
            db.close()

    scope = profile_scope()
    with open_persistence(scope, eager=True):
        path = store_location(scope)
        if path is None:
            raise RuntimeError("Hermes storage provider has no local database path")
        return Path(path).resolve(strict=True)


print(json.dumps({'home': str(get_hermes_home()), 'root': str(get_default_hermes_root()),
                  'config': str(get_config_path()), 'skills': str(get_skills_dir()),
                  'state_db': str(probe_store())}))
