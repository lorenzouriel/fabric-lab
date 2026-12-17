"""Publish the items in fabric/ to one workspace (ADR 0008, 0009).

Usage: python deploy/deploy.py RCD_DEV

Adds and updates items. Never deletes anything from the workspace.
"""

import argparse
import os
from pathlib import Path

from azure.identity import EnvironmentCredential, InteractiveBrowserCredential
from fabric_cicd import FabricWorkspace, publish_all_items

FABRIC_DIR = Path(__file__).resolve().parent.parent / "fabric"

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
