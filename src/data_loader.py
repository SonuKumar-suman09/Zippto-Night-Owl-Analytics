"""Data loading utilities for Zippto Night Owl Analytics (v1.1 dataset)."""

from __future__ import annotations

import json
import urllib.request
import zipfile
from pathlib import Path
from typing import Any
import pandas as pd

DATASET_URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_EXTRACTED_DIR = RAW_DIR / "extracted"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
EXPORTS_DIR = PROJECT_ROOT / "data" / "exports"


def ensure_raw_dataset(raw_dir: Path | None = None) -> Path:
    """Ensure raw v1.1 dataset is downloaded and extracted (for cloud deployment)."""
    base = raw_dir or RAW_EXTRACTED_DIR
    if (base / "orders.csv").exists():
        return base
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = RAW_DIR / "zippto_night_owl_v1.1.zip"
    if not zip_path.exists():
        urllib.request.urlretrieve(DATASET_URL, zip_path)
    base.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(base)
    return base


def load_raw_tables(raw_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    """Load all raw CSV tables from data/raw/extracted without modifying them."""
    base = ensure_raw_dataset(raw_dir)
    return {
        "orders": pd.read_csv(base / "orders.csv", low_memory=False),
        "customers": pd.read_csv(base / "customers.csv"),
        "stores": pd.read_csv(base / "stores.csv"),
        "riders": pd.read_csv(base / "riders.csv"),
        "experiment_assignment": pd.read_csv(base / "experiment_assignment.csv"),
        "cost_rider_by_hour": pd.read_csv(base / "cost_rider_by_hour.csv"),
    }


def load_cost_sheet(raw_dir: Path | None = None) -> dict[str, Any]:
    """Load cost_sheet.json parameters."""
    base = raw_dir or RAW_EXTRACTED_DIR
    with open(base / "cost_sheet.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_processed_orders(processed_dir: Path | None = None) -> pd.DataFrame:
    """Load the cleaned delivered orders dataset."""
    base = processed_dir or PROCESSED_DIR
    path = base / "clean_delivered_orders.csv"
    if not path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found at {path}. Run the cleaning pipeline first.")
    return pd.read_csv(path, parse_dates=["created_at_ist"])
