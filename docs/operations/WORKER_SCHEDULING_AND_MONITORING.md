# ITOMS Worker Scheduling and Monitoring

This runbook covers the existing one-shot worker commands. ITOMS does not start a scheduler inside the web process. Run workers as separate short-lived processes under a dedicated non-interactive ITOMS worker identity, using the deployed virtual environment and approved server-side environment/secret configuration.

## Required recurring workers

These are suggested starting intervals, not a hospital policy. The hospital IT operations owner must approve or adjust them against workload, SLA commitments, database capacity and on-call coverage.

| Command | Suggested interval | Reason |
|---|---:|---|
| \`flask --app itoms notifications-process-outbox --batch-size 25\` | Every 1 minute | Process due in-app notification deliveries. |
| \`flask --app itoms notifications-recover-outbox --stale-after 300\` | Every 1 minute | Recover claims left PROCESSING for at least five minutes. |
| \`flask --app itoms incidents-process-sla-escalations --batch-size 200\` | Every 1 minute | Evaluate minute-granularity 24x7 SLA escalation deadlines. Paused priorities are skipped automatically. |
| \`flask --app itoms sla-process-targets --batch-size 200\` | Every 1 minute | Equivalent alias for the SLA escalation worker (Phase D scheduler entry point). Use one or the other, not both, to avoid redundant runs. |
| \`flask --app itoms documents-retry-pending-deletions --batch-size 25\` | Every 15 minutes | Retry filesystem cleanup for already approved PENDING_DELETE documents only. |

Do not schedule these tasks using the Flask development server. Use the production virtual environment and set the working directory to the checked-out ITOMS release.

### Email worker — optional, disabled by default

Only after the hospital approves sender identity, message content, recipient privacy, SMTP credentials and the non-production delivery test, schedule:

\`\`\`bash
flask --app itoms notifications-process-email-outbox --batch-size 25
\`\`\`

A suggested starting interval after that approval is every minute. Email delivery is opt-in per notification; no email worker is enabled by this runbook. Do not automatically replay DEAD outbox rows. Review the failure and recipient/content first, then use the permission-controlled replay command.

## Windows Server — Task Scheduler

For each required worker, create a separate task:

1. Run under the approved dedicated ITOMS service account, whether or not a user is logged on. The account must have only the required application/document-store filesystem permissions and network access to MySQL/ICAP as applicable.
2. Select the trigger interval from the table above and enable **Run task as soon as possible after a scheduled start is missed**.
3. Program/script: the Flask executable inside the deployed virtual environment, for example \`C:\\ITOMS\\venv\\Scripts\\flask.exe\`.
4. Add arguments: the command and arguments from the table, for example \`--app itoms notifications-process-outbox --batch-size 25\`.
5. Start in: the absolute deployed project directory, for example \`C:\\ITOMS\\app\`.
6. Set **If the task is already running: Do not start a new instance** for each individual task. Keep separate task definitions for separate commands.
7. Configure task history/event forwarding and failure alerting. Do not put passwords, secrets or database credentials in task arguments. Supply them through the approved machine/service-account environment or secrets mechanism.

The example paths are placeholders; confirm the actual installation paths and service identity on the target host.

## Linux — systemd pattern

Create a separate oneshot service and timer for each recurring command. Example service for the in-app outbox:

\`\`\`ini
# /etc/systemd/system/itoms-notifications-outbox.service
[Unit]
Description=ITOMS in-app notification outbox worker
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=itoms-worker
Group=itoms-worker
WorkingDirectory=/opt/itoms
EnvironmentFile=/etc/itoms/itoms.env
ExecStart=/opt/itoms/venv/bin/flask --app itoms notifications-process-outbox --batch-size 25
\`\`\`

\`\`\`ini
# /etc/systemd/system/itoms-notifications-outbox.timer
[Unit]
Description=Run ITOMS in-app notification worker every minute

[Timer]
OnBootSec=1min
OnUnitActiveSec=1min
Persistent=true
Unit=itoms-notifications-outbox.service

[Install]
WantedBy=timers.target
\`\`\`

Create equivalent service/timer pairs for the remaining commands, changing names, descriptions and \`ExecStart\`/interval. Use a root-owned, access-restricted environment file or the hospital's approved secrets integration; never commit it. Then verify and enable each approved unit:

\`\`\`bash
sudo systemd-analyze verify /etc/systemd/system/itoms-*.service /etc/systemd/system/itoms-*.timer
sudo systemctl daemon-reload
sudo systemctl enable --now itoms-notifications-outbox.timer
sudo systemctl list-timers 'itoms-*'
\`\`\`

Do not copy the example \`/opt/itoms\` paths if deployment uses another location.

## Concurrency, restart and alerting

- These are bounded one-shot operations. Keep batch sizes at configured limits and prevent overlapping instances of the same scheduled command.
- Outbox claiming and stale recovery use row locks/idempotent state transitions; SLA escalation event uniqueness prevents duplicate escalation records. This is not a substitute for observing queue growth or database contention.
- Capture stdout/stderr in Windows Task Scheduler history/event forwarding or systemd journal. Never enable verbose SQL/secret logging.
- Alert on worker exit failure, a task that has not run for the agreed interval, increasing oldest-pending age/backlog, unexpected DEAD outbox backlog, and repeated PENDING_DELETE failures.
- The SQL observation queries in \`docs/architecture/NOTIFICATIONS.md\` can be used to build queue-depth and stale-claim monitoring. The operations owner must set explicit backlog/age thresholds and on-call routing; the application does not invent a universal threshold.
- Keep worker service credentials separate from the web process identity where OS/database privilege boundaries allow it. Grant no interactive login and no administrative desktop rights to the worker account.

## First-run acceptance

In a non-production deployment, run every command once by hand as the worker identity. Confirm:
- Exit code is zero.
- The correct queue/table state changes and repeated runs are idempotent.
- No operational row becomes visible to the wrong employee/team.
- Failure/retry/dead-letter behavior remains intact when MySQL is temporarily unavailable.
- Document retry handles only approved pending deletions.
- A scheduled run writes to protected operational logs and triggers an alert on a deliberately induced non-production failure.

Only after the first-run checks should the operations owner enable recurring timers/tasks.
