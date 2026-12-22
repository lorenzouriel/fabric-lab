"""Publish the items in fabric/ to one workspace (ADR 0008, 0009).

Usage: python deploy/deploy.py RCD_DEV

Adds and updates items. Never deletes anything from the workspace.
Then creates the RCD_OPERATIONS tables, which fabric-cicd does not deploy,
and replaces the ingestion registry with fabric/ingestion/metadata/ingestion_config.csv.
"""

import argparse
import csv
import os
import re
from pathlib import Path

import mssql_python
import requests
from azure.identity import EnvironmentCredential, InteractiveBrowserCredential
from fabric_cicd import FabricWorkspace, publish_all_items

FABRIC_DIR = Path(__file__).resolve().parent.parent / "fabric"

# Run in this order on every deployment. Each file is safe to run again.
OPERATIONS_DDL = [
    FABRIC_DIR / "ingestion/metadata/ddl/metadata.sql",
    FABRIC_DIR / "observability/operational-metadata/ddl/ops.sql",
]
REGISTRY_CSV = FABRIC_DIR / "ingestion/metadata/ingestion_config.csv"


def operations_database(workspace_id, credential):
    """Server and database name of RCD_OPERATIONS, from the Fabric API."""
    token = credential.get_token("https://api.fabric.microsoft.com/.default").token
    response = requests.get(
        f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}/sqlDatabases",
        headers={"Authorization": f"Bearer {token}"},
        timeout=60,
    )
    response.raise_for_status()
    for database in response.json()["value"]:
        if database["displayName"] == "RCD_OPERATIONS":
            return database["properties"]["serverFqdn"], database["properties"]["databaseName"]
    raise SystemExit("RCD_OPERATIONS was not found in the workspace.")


def load_registry(cursor):
    """Replace metadata.ingestion_config with the CSV. table_watermarks is never touched."""
    with REGISTRY_CSV.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames
        rows = [
            [
                (row[c] == "true") if c == "is_active" else (row[c] or None)
                for c in columns
            ]
            for row in reader
        ]
    cursor.execute("DELETE FROM metadata.ingestion_config")
    cursor.executemany(
        f"INSERT INTO metadata.ingestion_config ({', '.join(columns)}) "
        f"VALUES ({', '.join('?' for _ in columns)})",
        rows,
    )
    return len(rows)


def update_operations(server, database, credential):
    """Create the RCD_OPERATIONS tables, then load the registry."""
    connection = mssql_python.connect(
        f"Server={server};Database={database};Encrypt=yes",
        token_provider=credential,
        timeout=60,  # the database pauses when idle and takes a while to resume
        retry_policy=mssql_python.RetryPolicy(max_attempts=3, backoff="fixed", base_delay=10),
    )
    try:
        cursor = connection.cursor()
        for path in OPERATIONS_DDL:
            for batch in re.split(r"^\s*GO\s*$", path.read_text(encoding="utf-8"), flags=re.M | re.I):
                if batch.strip():
                    cursor.execute(batch)
            connection.commit()
            print(f"Ran {path.name}")
        count = load_registry(cursor)
        connection.commit()  # delete and insert succeed or fail together
        print(f"Loaded {count} rows into metadata.ingestion_config")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

parser = argparse.ArgumentParser(description="Publish fabric/ to a workspace.")
parser.add_argument("workspace", choices=["RCD_DEV", "RCD_QA", "RCD_PRD"])
workspace_name = parser.parse_args().workspace

if os.getenv("AZURE_CLIENT_SECRET"):
    # Pipeline: reads AZURE_TENANT_ID, AZURE_CLIENT_ID and AZURE_CLIENT_SECRET.
    credential = EnvironmentCredential()
elif workspace_name == "RCD_DEV":
    credential = InteractiveBrowserCredential()
else:
    parser.error(f"{workspace_name} is deployed by the pipeline only.")

workspace = FabricWorkspace(
    workspace_name=workspace_name,
    environment=workspace_name.removeprefix("RCD_"),  # DEV, QA or PRD in parameter.yml
    repository_directory=str(FABRIC_DIR),
    token_credential=credential,
)
publish_all_items(workspace)
update_operations(*operations_database(workspace.workspace_id, credential), credential)
