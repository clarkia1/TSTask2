import os, json, requests, yaml
from typing import Dict, Any, List, Optional

def _cfg():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def _auth():
    cfg = _cfg()
    base = os.environ.get(cfg["api"]["base_env"], "").rstrip("/")
    token = os.environ.get(cfg["api"]["token_env"], "")
    if not base or not token:
        raise RuntimeError("Set TRACE_BASE_URL and TRACE_API_TOKEN to push data")
    return base, {"Authorization": f"Bearer {token}"}

def ensure_types(type_names: List[str]) -> Dict[str, str]:
    """
    Ensure types exist by name; returns {name: id_or_name}
    Adjust if your API requires explicit IDs.
    """
    base, headers = _auth()
    resolved = {}
    for name in type_names:
        # Lookup
        r = requests.get(f"{base}/types/name/{name}", headers=headers, timeout=30)
        if r.status_code == 200:
            resolved[name] = name
            continue
        # Create
        r = requests.post(f"{base}/types", headers={**headers, "Content-Type":"application/json"},
                          json={"name": name}, timeout=30)
        r.raise_for_status()
        resolved[name] = name
    return resolved

def post_items_many(items_payload: List[Dict[str, Any]]) -> Any:
    base, headers = _auth()
    r = requests.post(f"{base}/items/many", headers={**headers, "Content-Type":"application/json"},
                      json=items_payload, timeout=180)
    r.raise_for_status()
    return r.json()
