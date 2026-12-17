# 0012. Database connectivity

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §4, §20.1

## Context

PostgreSQL, SQL Server and MongoDB run with Docker Compose, today on a developer's computer.
They will move to a VM. Database ports must not be exposed publicly (PRD §4).

## Decision

The on-premises data gateway, with the databases on a VM.

## Alternatives considered

- **VNet data gateway:** no software to patch, but it consumes capacity units while running
  and needs the databases to be reachable from an Azure virtual network.

## Consequences

- The gateway runs on Windows. It needs a Windows VM, or a second one if the databases run on
  Linux.
- Connections are bound per environment.
- Each connector still has to be tested through the gateway.
