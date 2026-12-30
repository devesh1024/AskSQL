"""Turn an uploaded CSV or Excel file into a read-only SQLite database.

The rest of the app (schema extraction, read-only execution, schema linking,
Gemini generation) works on any SQLite file, so an upload only needs to be
converted once and registered with core.register_db().
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import sqlite3
import tempfile
from pathlib import Path

import pandas as pd

import core

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_UPLOAD_ROWS = 200_000
UPLOAD_DIR = Path(tempfile.gettempdir()) / "text2sql_uploads"
SUPPORTED_EXTENSIONS = (".csv", ".xlsx")


def _identifier(name, fallback: str) -> str:
    """Make a safe SQL identifier: lowercase letters, digits, underscores."""
    s = re.sub(r"\W+", "_", str(name).strip()).strip("_").lower()
    if not s:
        s = fallback
    if s[0].isdigit():
        s = f"{fallback}_{s}"
    return s


def _unique(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for n in names:
        if n in seen:
            seen[n] += 1
            out.append(f"{n}_{seen[n]}")
        else:
            seen[n] = 0
            out.append(n)
    return out


def _read_csv(data: bytes) -> pd.DataFrame:
    for encoding in ("utf-8", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(data), encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not read the CSV file. Save it as UTF-8 and try again.")


def load_frames(filename: str, data: bytes) -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, str]]]:
    """Return ({table_name: DataFrame}, {table_name: {sql_column: original_column}}).

    A CSV gives one table; each Excel sheet gives one table.
    """
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError(f"File is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    lower = filename.lower()
    if lower.endswith(".csv"):
        frames = {Path(filename).stem: _read_csv(data)}
    elif lower.endswith(".xlsx"):
        frames = pd.read_excel(io.BytesIO(data), sheet_name=None, engine="openpyxl")
    else:
        raise ValueError("Unsupported file type. Upload a .csv or .xlsx file.")

    cleaned: dict[str, pd.DataFrame] = {}
    originals: dict[str, dict[str, str]] = {}
    table_names = _unique([_identifier(n, "table") for n in frames])
    for raw_name, table in zip(frames, table_names):
        df = frames[raw_name]
        if len(df) > MAX_UPLOAD_ROWS:
            raise ValueError(f"Sheet '{raw_name}' has more than {MAX_UPLOAD_ROWS:,} rows.")
        df = df.dropna(how="all")
        if df.shape[1] == 0 or df.empty:
            raise ValueError(f"Sheet '{raw_name}' has no usable rows or columns.")
        original = list(df.columns)
        df.columns = _unique([_identifier(c, "column") for c in original])
        originals[table] = dict(zip(df.columns, (str(c) for c in original)))
        cleaned[table] = df
    return cleaned, originals


def build_db(filename: str, data: bytes) -> dict:
    """Create (or reuse) a SQLite file for this upload and register it with core.

    Returns {"db_id", "path", "tables", "column_names"}; column_names maps each
    table's SQL column names to the original names in the user's file.
    """
    digest = hashlib.sha256(data).hexdigest()[:16]
    db_id = f"upload_{digest}"
    path = UPLOAD_DIR / f"{db_id}.sqlite"

    frames, originals = load_frames(filename, data)
    if not path.exists():
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        if tmp.exists():
            tmp.unlink()
        conn = sqlite3.connect(tmp)
        try:
            for table, df in frames.items():
                df.to_sql(table, conn, index=False, if_exists="replace")
            conn.commit()
        finally:
            conn.close()
        os.replace(tmp, path)  # atomic: a half-written file never gets used

    core.register_db(db_id, path)
    return {"db_id": db_id, "path": str(path), "tables": list(frames), "column_names": originals}