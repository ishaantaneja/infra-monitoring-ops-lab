# Practice high-priority ticket log

Markdown view of [ticket-log.csv](ticket-log.csv). Rows with `sample_type` set to `sample-template` are format examples only. Hosts use `example.com` names and RFC 5737 documentation addresses. They are not closed customer incidents.

Copy a row, give it a new ticket ID, and follow [docs/l1-outage.md](../docs/l1-outage.md) and [docs/severity-1-escalation.md](../docs/severity-1-escalation.md) when you log real lab work. Use [templates/status-update.md](../templates/status-update.md) and [templates/follow-up.md](../templates/follow-up.md) for updates.

| ticket_id | sample_type | priority | host | summary | status | open_time | notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-SAMPLE-01 | sample-template | severity-1 | lab-host.example.com | Lab host does not answer ICMP or SSH | open | 2026-11-28T09:00:00+05:30 | Sample template row. Copy this format for a real lab ticket. Not a closed customer incident. |
| T-SAMPLE-02 | sample-template | severity-1 | web.lab.example.com | HTTPS service on tcp/443 does not accept connections | open | 2026-11-30T18:45:00+05:30 | Sample template row. Copy this format for a real lab ticket. Not a closed customer incident. |
| T-SAMPLE-03 | sample-template | high | 192.0.2.10 | HTTP service on tcp/80 failed a check then recovered | open | 2026-11-29T14:10:00+05:30 | Sample template row. Copy this format for a real lab ticket. Not a closed customer incident. |
| T-SAMPLE-04 | sample-template | high | 198.51.100.25 | Follow-up check after a previous lab host alert | open | 2026-12-01T08:30:00+05:30 | Sample template row. Copy this format for a real lab ticket. Not a closed customer incident. |
