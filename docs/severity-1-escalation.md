# Severity-1 escalation procedure

Practice path for a severity-1 lab outage: identify it, escalate to the team that can fix it, notify stakeholders, and hand over a clear record. Times below are lab practice timings, not customer SLAs.

## When an issue is severity-1 in this lab

Treat the event as severity-1 when any of these is true:

- A monitored lab host is unreachable and a second check still fails.
- A lab service that users depend on is fully down (not only slow or partly degraded).
- Several lab hosts or services fail at the same time and you cannot name a single local cause.

Degraded but still serving traffic, or a single failed check that then clears, is not severity-1. Keep those on the L1 outage path in [l1-outage.md](l1-outage.md).

## Lab practice timings

These timings start when you first confirm the symptom.

1. Confirm the issue and open or update a high-priority ticket within 5 minutes.
2. Finish the first-line checks in [l1-outage.md](l1-outage.md) within 15 minutes.
3. If the service is still down at 15 minutes, or sooner if the checks are clearly outside L1, escalate immediately. Do not wait to "try one more thing" past this point.

## Escalate to the relevant team

1. Set the ticket `status` to `escalated`.
2. Choose the team from what you have already seen, for example:
   - Host or operating-system team if the host itself is down, or CPU, memory or disk is exhausted.
   - Application or service team if the host is up but the service port stays down.
   - Network team if more than one host is unreachable or checks fail only on one path.
3. Hand over, in writing, the host or service name, the start time, the current symptom, every check you ran, and what you are asking the next team to do.
4. Stay on the ticket until that team acknowledges the handover. Do not close it as part of the escalation.

## Notify stakeholders

1. Copy [templates/status-update.md](../templates/status-update.md).
2. Say what is down, since when, who is now working it, and when the next update will come.
3. Send the update to the people waiting on the service and to the team you escalated to. Keep later updates on the same ticket ID.
4. Send a further update when the owner changes, when service returns, or when the next promised check time is reached, even if nothing has changed.

## After service returns

1. Confirm with a fresh `check_host.sh` or `check_service.sh` run, and with the dashboard if the Compose lab is up.
2. Copy [templates/follow-up.md](../templates/follow-up.md). Note the restore time, the follow-up check time, and any remaining work.
3. Leave `status` as `monitoring` until the follow-up check is done, then close only if the service stayed up. Record the close time and a short summary. Do not invent a root cause you did not actually find.
