# 0017. Streaming transport

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §10.3, §10.4, §20.6

## Context

RT-013 (P0) requires buffering and recovery. RT-004 (P0) requires Eventstream. The generator
sends a few thousand telemetry events every five minutes.

## Decision

The collector sends to an Eventstream custom endpoint over the Kafka protocol. No Event Hubs.

- Events are sent as JSON.
- Buffering is the Fabric exporter's persistent queue on disk
  ([0011](0011-collector-dual-export.md)).
- The endpoint's connection string is an environment variable on the collector host, never in
  the repository.

## Alternatives considered

- **Collector to Event Hubs to Eventstream:** a durable buffer with independent replay, but
  another service to pay for and run.
- **Collector directly to Eventhouse:** bypasses Eventstream (RT-004), which also writes the
  Bronze copy ([0002](0002-separate-batch-and-streaming-paths.md)).

## Consequences

- Recovery is limited to what the collector queue holds.
- Once an Eventstream exists, test that the Kafka exporter connects and that queued data
  arrives after a simulated outage.

## Revisit when

A load or failure test shows lost or unrecoverable events.
