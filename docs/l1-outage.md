# L1 outage procedure

Practice steps for a first-line response to a lab host or service outage. Times in this document are lab practice timings, not customer SLAs. Use [tickets/ticket-log.csv](../tickets/ticket-log.csv) to record the work and copy the templates in [templates/](../templates/) instead of inventing values.

## 1. Identify the issue

1. Note the source: a Prometheus alert, a Grafana panel, a `check_host.sh` / `check_service.sh` result, or a report from a lab user.
2. Record the time you noticed it (ISO 8601 with offset), the host or service, and the exact alert or check output.
3. Confirm the symptom is still present with a second check. For a host, run `scripts/check_host.sh`. For a port or service, run `scripts/check_service.sh HOST PORT`.
4. If the second check is clean, log a short note that the alert did not repeat and keep watching. Do not open a high-priority ticket for a single cleared blip unless it happens again.

## 2. Confirm scope

1. Check whether the failure is one host, one service on that host, or more than one lab target.
2. Look at the Grafana [Lab Host Health](../grafana/dashboards/lab-host-health.json) dashboard and the Prometheus targets or alerts page if the Compose lab is running.
3. Write down what is still working and what is not. That snapshot goes into the ticket and any later escalation.

## 3. Open or update a ticket

1. Copy a `sample-template` row in [tickets/ticket-log.csv](../tickets/ticket-log.csv) into a new ticket ID. Leave the shipped sample rows as they are.
2. Set priority from the symptoms (see [severity-1-escalation.md](severity-1-escalation.md) for when something is severity-1).
3. Set `status` to `open`. Leave `sample_type` blank on a ticket you are actually working. Keep `sample-template` only on the format-example rows.
4. Do not store passwords, tokens or other secrets in the log.

## 4. First-line checks

Work through these only as far as they apply. Stop and escalate when the issue is outside this list or the lab severity-1 timing is reached.

1. Confirm the host answers ping or a known TCP port.
2. Confirm the affected service port accepts a connection.
3. Note any recent restart, config change or disk-space / memory / CPU alert on that host.
4. Record each check, the time, and the result in the ticket notes.

If the service returns during these checks, update the ticket, send a [status update](../templates/status-update.md), and move to follow-up rather than closing immediately.

## 5. Escalate, notify and follow up

1. If the issue is severity-1, or first-line checks cannot restore service within the lab timing in [severity-1-escalation.md](severity-1-escalation.md), escalate using that procedure.
2. Send a [status update](../templates/status-update.md) to the people who need to know: what is down, since when, what you have checked, and who owns the next step.
3. After a fix or a workaround, use the [follow-up template](../templates/follow-up.md). Close the ticket only when the service has stayed up through a follow-up check and the reporter, if any, has been told. Do not invent a closure to fill the log.
