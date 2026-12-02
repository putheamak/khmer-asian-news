"""Shared helpers: paths, settings, JSON store, logging."""
from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("KAN_ROOT", Path(__file__).resolve().parent.parent))
DATA = ROOT / "data"

log = logging.getLogger("khmerasian")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def log_to_file(name: str = "last_run.log") -> None:
    """Also write this run's log to data/<name>, so problems can be read from the repository."""
    DATA.mkdir(parents=True, exist_ok=True)
    h = logging.FileHandler(DATA / name, mode="w", encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)


def load_yaml(name: str, default=None):
    try:
        with open(ROOT / name, encoding="utf-8") as f:
            return yaml.safe_load(f) or default
    except FileNotFoundError:
        return default


def load_config() -> dict:
    return load_yaml("config.yaml", {})


def short_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]


def read_json(path: Path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    tmp.replace(path)
