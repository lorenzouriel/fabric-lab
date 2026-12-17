#!/usr/bin/env python3
"""Structural checks for the ingestion registry. No dependencies, no Fabric access.

Usage: python3 tests/ingestion/validate_registry.py [path/to/ingestion_config.csv]
"""

import csv
import re
import sys
from collections import Counter
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "fabric/ingestion/metadata/ingestion_config.csv"

COLUMNS = [
    "source_system", "source_type", "source_database", "source_schema", "source_object",
    "target_layer", "target_path", "load_strategy", "primary_key", "watermark_column",
    "is_active", "frequency", "execution_group",
]

# PRD §2.1
INVENTORY = {
    "postgresql": 16, "sqlserver": 9, "mongodb": 13,
    "parquet": 6, "csv": 3, "xlsx": 2, "otel": 6,
}

ENUMS = {
    "source_type": set(INVENTORY),
    "target_layer": {"bronze", "eventhouse"},
    "load_strategy": {"full", "incremental", "cdc", "snapshot", "streaming"},
    "is_active": {"true", "false"},
}

REQUIRED = ["source_system", "source_object", "target_path", "frequency", "execution_group"]

FORBIDDEN = {
    "a URL or connection string": re.compile(r"://|\b(server|host|data source)\s*=", re.I),
    "a credential": re.compile(r"\b(password|pwd|secret|accountkey|sharedaccesskey|sig)\s*=", re.I),
    "an IP address": re.compile(r"\b\d{1,3}(\.\d{1,3}){3}\b"),
    "a host name": re.compile(r"\b[\w-]+\.(com|net|io|local|internal|cloud)\b|\blocalhost\b|:\d{2,5}\b", re.I),
}


def validate(path):
    errors = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            return [f"columns must be exactly {COLUMNS}, found {reader.fieldnames}"]
        rows = list(reader)

    for line, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            errors.append(f"line {line}: wrong number of fields")
            continue

        def fail(message):
            errors.append(f"line {line} ({row['source_object']}): {message}")

        for column, allowed in ENUMS.items():
            if row[column] not in allowed:
                fail(f"{column} {row[column]!r} is not one of {sorted(allowed)}")
        for column in REQUIRED:
            if not row[column].strip():
                fail(f"{column} is empty")

        streaming = row["load_strategy"] == "streaming"
        if streaming != (row["source_type"] == "otel"):
            fail("load_strategy 'streaming' and source_type 'otel' must go together")
        if streaming != (row["target_layer"] == "eventhouse"):
            fail("load_strategy 'streaming' and target_layer 'eventhouse' must go together")

        # Inactive rows may be incomplete until the source schema has been checked.
        if row["is_active"] == "true":
            if row["load_strategy"] == "incremental" and not row["watermark_column"]:
                fail("active incremental row needs a watermark_column")
            database = row["source_type"] in {"postgresql", "sqlserver", "mongodb"}
            if database and not row["primary_key"]:
                fail("active database row needs a primary_key to append by key")
            if row["source_type"] in {"postgresql", "sqlserver"} and not row["source_schema"]:
                fail("active relational row needs a source_schema")

        for column, value in row.items():
            for what, pattern in FORBIDDEN.items():
                if pattern.search(value):
                    fail(f"{column} looks like it contains {what}")

    if errors:
        return errors

    counts = Counter(row["source_type"] for row in rows)
    for source_type, expected in INVENTORY.items():
        if counts[source_type] != expected:
            errors.append(f"expected {expected} {source_type} datasets, found {counts[source_type]}")

    identity = ("source_system", "source_database", "source_schema", "source_object")
    for name, columns in (("source", identity), ("target_path", ("target_path",))):
        seen = Counter(tuple(row[c] for c in columns) for row in rows)
        errors += [f"duplicate {name}: {'/'.join(key)}" for key, n in seen.items() if n > 1]

    return errors


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    errors = validate(path)
    for error in errors:
        print(error)
    print(f"{path.name}: {'FAILED, ' + str(len(errors)) + ' error(s)' if errors else 'OK'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
