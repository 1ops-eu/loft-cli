# kind: systemd_timer

> Schedule recurring tasks using systemd timers — the modern alternative to cron. Generates a `.timer` unit (the schedule) and a companion oneshot `.service` unit (the command to run).

---

## Why systemd Timers Instead of Cron?

| | Cron | systemd Timer |
|---|---|---|
| **Logging** | Scattered, no journal integration | Integrated — `journalctl -u name.timer` |
| **Missed runs** | Lost forever | Catches up on next boot (`Persistent=true`) |
| **Dependencies** | None | Can depend on network, mounts, other services |
| **Resource control** | None | cgroups — CPU/memory limits via unit directives |
| **Accuracy** | Fixed 1-minute granularity | Sub-second to hours via `AccuracySec` |
| **Status** | No built-in check | `systemctl status`, `systemctl list-timers` |
| **Management** | Scattered crontab files | One `.timer` + `.service` pair per job |

---

## What It Does

1. Writes a `<name>.service` unit file (`Type=oneshot` — runs once per trigger, not a daemon)
2. Writes a `<name>.timer` unit file with the schedule
3. Runs `systemctl daemon-reload`
4. Enables and starts the timer (`systemctl enable --now <name>.timer`)

The timer automatically activates the same-named service (systemd convention: `foo.timer` triggers `foo.service`).

---

## Example

```yaml
kind: systemd_timer

meta:
  name: nightly-cleanup
  description: Nightly database cleanup job

host:
  name: prod-1
  address: 203.0.113.10
  os_family: debian

login:
  user: deploy
  private_key: ~/.ssh/id_ed25519
  port: 2222

timer:
  timer_name: nightly-cleanup
  description: Run cleanup script every night at 2am
  on_calendar: "*-*-* 02:00:00"
  persistent: true
  accuracy_sec: 1min

service:
  exec_start: /usr/local/bin/cleanup.sh --database myapp
  user: deploy
  working_directory: /opt/myapp
  environment:
    DB_HOST: 127.0.0.1
```

---

## Schema

### `timer` — the schedule

Controls _when_ your command runs. Becomes a `.timer` unit file on the server.

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `timer_name` | string | Yes | — | Unit name without `.timer` suffix. Creates `<name>.timer` + `<name>.service`. |
| `description` | string | No | `""` | Human-readable description shown in `systemctl status` and journal logs. |
| `on_calendar` | string | Yes | — | Systemd calendar expression (see table below). |
| `persistent` | bool | No | `true` | Catch up missed runs after reboot/downtime. Recommended to keep enabled. |
| `accuracy_sec` | string | No | `1min` | Timer precision — see Accuracy section below. |

### `service` — the command

Controls _what_ runs when the timer fires. Becomes a `.service` unit file (`Type=oneshot`).

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `exec_start` | string | Yes | — | Full command to execute. Must be an absolute path. |
| `user` | string | No | `root` | OS user to run the command as. |
| `group` | string | No | `root` | OS group. Typically matches the user. |
| `working_directory` | string | No | — | Sets the current directory before running the command. Useful for scripts with relative paths. |
| `environment` | dict | No | `{}` | Key-value pairs passed as environment variables (each becomes an `Environment=` line in the unit file). |

---

## Calendar Expressions

systemd uses its own calendar specification format:

| Schedule | Expression |
|---|---|
| Every day at midnight | `daily` |
| Every day at 2 AM | `*-*-* 02:00:00` |
| Every hour | `hourly` |
| Every 15 minutes | `*:0/15` |
| Every Monday at 3 AM | `Mon *-*-* 03:00:00` |
| First day of the month | `*-*-01 00:00:00` |

See `man systemd.time` for the full specification. You can test expressions with `systemd-analyze calendar "daily"`.

---

## Accuracy (`accuracy_sec`)

Controls how much systemd is allowed to drift the timer for power-saving batching:

| Value | Meaning |
|---|---|
| `1s` | Fire as precisely as possible (highest CPU wake-ups) |
| `1min` | Up to 1 minute drift — good balance (default) |
| `5min` | Allows batching with other timers |
| `15min` | Relaxed — good for non-time-critical jobs |
| `1h` | Very relaxed — "sometime this hour" |

For most users, `1min` (the default) is the right choice.

---

## Versus `kind: backup_job`

For database backups, prefer [`kind: backup_job`](backup-job.md) — it provides structured backup declarations with retention policy and is purpose-built for that use case. `systemd_timer` is for generic scheduled scripts.
