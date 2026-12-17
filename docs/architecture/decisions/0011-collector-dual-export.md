# 0011. OpenTelemetry Collector exports to Fabric and the existing stack

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §10.4, §15.1

## Context

Loki, Tempo, Prometheus and Grafana already serve operational monitoring.

## Decision

The collector exports to Fabric and to the existing stack in parallel. Telemetry is never
extracted from Loki, Tempo or Prometheus when the collector can export it directly.

- The collector and its original configuration belong to `rcd-corp`, which is not changed. This
  repository keeps its own copy of the configuration in `fabric/realtime/otel-collector/`, with
  a Docker Compose override that mounts it instead of the original.
- The Fabric exporter has its own persistent queue on disk.
- Latency is measured only on streamed data. `generate` backfills old timestamps.

## Alternatives considered

- **Pull from the existing stores:** adds delay and inherits their retention and sampling.
- **Replace the stack with Fabric:** removes working monitoring before its successor is proven.
- **Edit the configuration in `rcd-corp`:** one copy, but changes the source project.

## Consequences

- Telemetry is stored twice, with two costs.
- A failing Fabric exporter must not stall the other exporters or lose data on a restart.
  Verify in load testing.
- Changes to the original configuration must be copied by hand.
- The exporter is Kafka to an Eventstream custom endpoint ([0017](0017-streaming-transport.md)).
  The configuration and override files wait for an Eventstream to point at.
- The signal type of each of the six datasets must be checked against real payloads.
