# Infrastructure Lab: Monitoring Alerts And Outage Escalation

Prometheus alert rules, a Grafana dashboard config, Linux host and service checks, and a Compose file for a local lab host. Sample uptime alerts can be recorded from the check scripts or from the synthetic events in [samples/](samples/). Written L1 outage and severity-1 escalation procedures sit next to a practice high-priority ticket log and blank status-update / follow-up templates.

All files under [samples/](samples/) are synthetic. They use RFC 5737 documentation addresses and `example.com` names. They are not real customer incidents or production uptime metrics. This repository was not deployed as a live monitoring platform.

Pinned image tags, current as of 2026-12-01: Prometheus 3.16.0, node_exporter 1.13.1, Grafana 13.3.2.

## What's where

| Path | Contents |
| --- | --- |
| [docker-compose.yml](docker-compose.yml) | Local Prometheus, node-exporter and Grafana |
| [prometheus/prometheus.yml](prometheus/prometheus.yml) | Scrape config for the lab host exporter |
| [prometheus/alerts.yml](prometheus/alerts.yml) | Uptime, CPU, memory and disk alert rules (lab sample thresholds) |
| [grafana/dashboards/lab-host-health.json](grafana/dashboards/lab-host-health.json) | Dashboard for those lab metrics |
| [grafana/provisioning/](grafana/provisioning/) | Grafana datasource and dashboard provider |
| [scripts/](scripts/) | Host and service checks, plus a recorder for sample uptime alerts |
| [samples/uptime_events.csv](samples/uptime_events.csv) | Synthetic uptime events used to practice the recorder |
| [docs/l1-outage.md](docs/l1-outage.md) | L1 outage procedure |
| [docs/severity-1-escalation.md](docs/severity-1-escalation.md) | Severity-1 escalation procedure |
| [templates/](templates/) | Blank status-update and follow-up templates |
| [tickets/ticket-log.csv](tickets/ticket-log.csv) | Practice high-priority ticket log. Shipped rows are labelled `sample-template`. |
| [tests/](tests/) | Config and script tests |

## Start the Compose lab

Docker and Docker Compose are required. From the repository root:

```bash
docker compose -f docker-compose.yml up -d
```

Then open Prometheus at http://127.0.0.1:9090 and Grafana at http://127.0.0.1:3000. Grafana's built-in first login is `admin` / `admin`. The Lab Host Health dashboard is provisioned automatically. Ports are bound to localhost only.

node-exporter is configured with the official host rootfs mount and `pid: host` so it can read lab-host metrics. On Docker Desktop, if that volume mount fails, drop `,rslave` from the `node-exporter` volume in `docker-compose.yml`.

Stop the lab with `docker compose -f docker-compose.yml down`. Data in the Compose volumes is local and is not part of this repository.

## Run the Linux scripts

From the repository root. No third-party Python packages are required.

```bash
# ICMP check (use --port for a TCP check instead)
./scripts/check_host.sh 127.0.0.1
./scripts/check_host.sh --port 22 127.0.0.1

# Service port check
./scripts/check_service.sh 127.0.0.1 22

# Record synthetic sample events
python3 scripts/record_alert.py --input samples/uptime_events.csv --output-dir output

# Record a live lab check (example)
./scripts/check_host.sh --port 22 127.0.0.1 | python3 scripts/record_alert.py --stdin --output-dir output
```

`record_alert.py` writes `output/alerts.csv` and `output/alerts.json`. Do not commit that output, or any real incident data.

## Validate configs and run tests

```bash
python3 -m unittest discover -s tests -v
```

If `promtool` is on your `PATH` (it ships with Prometheus, for example the `prom/prometheus` image), you can also run:

```bash
promtool check config prometheus/prometheus.yml
promtool check rules prometheus/alerts.yml
promtool test rules prometheus/alerts_test.yml
```

Copy a `sample-template` row from the ticket log when you practice the procedures. Do not commit secrets or real customer tickets.

MIT License.
