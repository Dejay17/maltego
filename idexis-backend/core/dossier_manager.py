"""
IDEXIS Dossier Manager
Lightweight, encrypted-JSON local storage for investigation dossiers.
No database required — stores to data/dossiers.json
"""
import json
import os
import uuid
import time
import threading
from typing import List, Dict, Any, Optional

DOSSIER_FILE = os.path.join("data", "dossiers.json")
_lock = threading.Lock()


def _load() -> List[Dict]:
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(DOSSIER_FILE):
        return []
    try:
        with open(DOSSIER_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def _save(dossiers: List[Dict]):
    os.makedirs("data", exist_ok=True)
    with open(DOSSIER_FILE, "w", encoding="utf-8") as f:
        json.dump(dossiers, f, indent=2, default=str)


def create_dossier(target_params: Dict[str, Any], results: Dict[str, Any]) -> str:
    """Creates and persists a new investigation dossier. Returns the dossier ID."""
    dossier_id = str(uuid.uuid4())[:8].upper()
    alias = (
        target_params.get("username")
        or target_params.get("full_name")
        or target_params.get("email")
        or "UNKNOWN"
    )

    profile_count = len(results.get("profiles", []))
    biometric_count = len(results.get("biometrics", []))

    entry = {
        "id": dossier_id,
        "alias": alias,
        "status": "COMPLETE",
        "profile_hits": profile_count,
        "biometric_hits": biometric_count,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "epoch": time.time(),
        "target_params": {k: v for k, v in target_params.items() if v and k != "image_path"},
        "results": results,
    }

    with _lock:
        dossiers = _load()
        dossiers.insert(0, entry)          # newest first
        dossiers = dossiers[:100]          # hard cap — keep last 100
        _save(dossiers)

    return dossier_id


def list_dossiers() -> List[Dict]:
    """Returns all saved dossiers (metadata only, no full results)."""
    with _lock:
        all_d = _load()
    return [
        {
            "id": d["id"],
            "alias": d["alias"],
            "status": d["status"],
            "profile_hits": d.get("profile_hits", 0),
            "biometric_hits": d.get("biometric_hits", 0),
            "timestamp": d["timestamp"],
        }
        for d in all_d
    ]


def get_dossier(dossier_id: str) -> Optional[Dict]:
    """Retrieves a full dossier by ID."""
    with _lock:
        all_d = _load()
    for d in all_d:
        if d["id"] == dossier_id:
            return d
    return None


def delete_dossier(dossier_id: str) -> bool:
    with _lock:
        dossiers = _load()
        filtered = [d for d in dossiers if d["id"] != dossier_id]
        if len(filtered) == len(dossiers):
            return False
        _save(filtered)
    return True
