"""Pydantic v2 models for kind: systemd_timer YAML specs.

Deploy scheduled execution via systemd timers — the modern alternative to
cron.  The planner generates both a .timer (the schedule) and a companion
.service (Type=oneshot, the command) unit file, writes them to
/etc/systemd/system/, and runs daemon-reload + enable --now.

Advantages over cron: integrated logging via journalctl, automatic catch-up
of missed runs (Persistent=true), dependency ordering, cgroup resource
control, and first-class status visibility via systemctl.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from loft_cli_core.specs.bootstrap_schema import (
    CheckBlock,
    HostBlock,
    InventoryBlock,
    MetaBlock,
)


class TimerConfig(BaseModel):
    """Configuration for the systemd timer unit (.timer file — the schedule)."""

    model_config = ConfigDict(extra="forbid")

    timer_name: str = Field(
        description=(
            "Name for the timer unit (without the .timer suffix). Used as the "
            "systemd unit name, e.g. 'backup-db' creates backup-db.timer and "
            "backup-db.service."
        ),
        json_schema_extra={"placeholder": "e.g. backup-db"},
    )
    description: str = Field(
        default="",
        description=(
            "Human-readable description shown in systemctl status output and " "journal logs."
        ),
        json_schema_extra={"placeholder": "Daily database backup"},
    )
    on_calendar: str = Field(
        description=(
            "Systemd OnCalendar expression that defines when the command runs. "
            "Common values: 'daily' (midnight), '*-*-* 02:00:00' (2 AM daily), "
            "'hourly', '*:0/15' (every 15 min), 'Mon *-*-* 03:00:00' (Mondays "
            "at 3 AM), '*-*-01 00:00:00' (1st of each month). "
            "See 'man systemd.time' for the full specification."
        ),
        json_schema_extra={
            "placeholder": "*-*-* 02:00:00",
            "options": [
                "daily",
                "*-*-* 02:00:00",
                "hourly",
                "*:0/15",
                "Mon *-*-* 03:00:00",
                "*-*-01 00:00:00",
            ],
        },
    )
    persistent: bool = Field(
        default=True,
        description=(
            "When true, if the server was off when a scheduled run was due, "
            "systemd will catch up and run the missed job on next boot. "
            "Recommended to keep enabled."
        ),
    )
    accuracy_sec: str = Field(
        default="1min",
        description=(
            "How precisely the timer must fire. '1s' = exactly on time (highest "
            "CPU wake-ups), '1min' = up to 1 minute drift (default, good balance), "
            "'5min'+ = allows batching with other timers (saves energy). "
            "Most users should keep '1min'."
        ),
        json_schema_extra={"options": ["1s", "1min", "5min", "15min", "1h"]},
    )


class TimerServiceConfig(BaseModel):
    """Configuration for the oneshot service triggered by the timer (.service file — the command).

    Type=oneshot means the service runs once per timer trigger and then exits,
    rather than staying active as a long-running daemon.
    """

    model_config = ConfigDict(extra="forbid")

    exec_start: str = Field(
        description=(
            "Full command to execute when the timer fires. Must be an absolute "
            "path, e.g. '/usr/local/bin/cleanup.sh --database myapp'."
        ),
        json_schema_extra={"placeholder": "/usr/local/bin/my-script.sh"},
    )
    user: str = Field(
        default="root",
        description=(
            "OS user to run the command as. Defaults to root. Use a non-root "
            "user when the script doesn't need elevated privileges."
        ),
        json_schema_extra={"placeholder": "root"},
    )
    group: str = Field(
        default="root",
        description="OS group to run the command as. Typically matches the user.",
        json_schema_extra={"placeholder": "root"},
    )
    working_directory: str | None = Field(
        default=None,
        description=(
            "Sets the current directory before running the command. Useful when "
            "your script uses relative paths or reads config files from a "
            "specific location, e.g. '/opt/myapp'."
        ),
        json_schema_extra={"placeholder": "/opt/myapp"},
    )
    environment: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Key-value pairs passed as environment variables to the command. "
            "Each pair becomes an Environment= line in the .service unit file, "
            "e.g. DB_HOST=127.0.0.1, LOG_LEVEL=info."
        ),
        json_schema_extra={"placeholder": "KEY=value"},
    )


class SystemdTimerLoginBlock(BaseModel):
    """Login defaults matching post-bootstrap convention (admin@2222)."""

    model_config = ConfigDict(extra="forbid")

    user: str = Field(
        default="admin",
        description="SSH username for connecting to the server.",
        json_schema_extra={"placeholder": "admin"},
    )
    private_key: str = Field(
        default="~/.ssh/id_ed25519",
        description="Path to the SSH private key for this connection.",
        json_schema_extra={"placeholder": "~/.ssh/id_ed25519"},
    )
    password: str | None = Field(
        default=None,
        description="SSH password. Use only when key auth is not available.",
        json_schema_extra={"placeholder": "Leave empty for key-based auth"},
    )
    port: int = Field(
        default=2222,
        description="SSH port on the server (post-bootstrap default is 2222).",
        json_schema_extra={"placeholder": "2222"},
    )


class SystemdTimerLocalBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state_dir: str = Field(
        default="",
        description="Override the local state directory. Defaults to ~/.loft-cli/.",
        json_schema_extra={"placeholder": "~/.loft-cli/"},
    )
    inventory: InventoryBlock = Field(
        default_factory=InventoryBlock, description="Controls local inventory database recording."
    )


class SystemdTimerSpec(BaseModel):
    """Spec for deploying scheduled execution via systemd timers.

    Generates a .timer unit (the schedule) and a .service unit (the command),
    deploys both to /etc/systemd/system/, and activates the timer. The modern
    alternative to cron with integrated logging, missed-run catch-up, and
    first-class systemctl visibility.
    """

    model_config = ConfigDict(extra="forbid")

    kind: Literal["systemd_timer"]
    meta: MetaBlock
    host: HostBlock
    login: SystemdTimerLoginBlock = Field(default_factory=SystemdTimerLoginBlock)
    timer: TimerConfig
    service: TimerServiceConfig
    local: SystemdTimerLocalBlock = Field(default_factory=SystemdTimerLocalBlock)
    checks: list[CheckBlock] = Field(default_factory=list)
