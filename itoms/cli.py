"""Register platform CLI commands."""
from __future__ import annotations

import click
import mysql.connector
from flask import Flask


def register_cli(app: Flask) -> None:
    """Register migration management command."""
    @app.cli.command("bootstrap-admin")
    def bootstrap_admin() -> None:
        """Interactively create the one-time first department-scoped administrator."""
        from itoms.services.bootstrap import BootstrapError, bootstrap_first_administrator
        click.echo("Run only on a trusted host after applying all migrations.")
        click.echo("This is a one-time operation. Password input is hidden.")
        try:
            employee_id = bootstrap_first_administrator(
                employee_code=click.prompt("Employee code"),
                full_name=click.prompt("Full name"),
                username=click.prompt("Login username"),
                email=click.prompt("Email (optional)", default="", show_default=False),
                department_id=click.prompt("Existing active department ID", type=int),
                password=click.prompt("Initial password", hide_input=True, confirmation_prompt=True),
            )
        except (BootstrapError, ValueError) as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Initial administrator created (employee ID: {employee_id}).")
        click.echo("Change the password at first login and enroll TOTP immediately.")



    @app.cli.command("seed-demo-data")
    @click.option("--confirm", is_flag=True, help="Confirm synthetic local demo-data creation.")
    def seed_demo_data_command(confirm: bool) -> None:
        """Seed demo records in the local itoms_dev database only."""
        if not confirm:
            raise click.ClickException("Refusing to seed without --confirm.")
        from itoms.services.demo_seed import seed_demo_data
        try:
            result = seed_demo_data()
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        except mysql.connector.Error:
            raise click.ClickException(
                "Demo seed aborted: database connection failed; no changes were made."
            ) from None
        click.echo("Demo seed complete; every demo account remains DISABLED:")
        for key, value in result.items():
            click.echo(f"  {key}: {value}")

    @app.cli.command("incidents-process-sla-escalations")
    @click.option("--batch-size", default=200, type=click.IntRange(1, 1000))
    def incidents_process_sla_escalations(batch_size: int) -> None:
        """Check due incidents and create idempotent in-app SLA escalations."""
        from itoms.services.sla_escalations import process_sla_escalations
        result = process_sla_escalations(batch_size=batch_size)
        click.echo(
            f"Created {result['events_created']} escalation event(s) and "
            f"{result['notifications_created']} in-app notification(s)."
        )

    @app.cli.command("notifications-process-outbox")
    @click.option("--batch-size", default=25, type=click.IntRange(1, 100))
    def notifications_process_outbox(batch_size: int) -> None:
        """Complete due in-app outbox rows; EMAIL remains queued until an SMTP worker is configured."""
        from itoms.services.notifications import process_in_app_outbox_batch
        processed = process_in_app_outbox_batch(batch_size=batch_size)
        click.echo(f"Completed {processed} in-app outbox item(s).")

    @app.cli.command("notifications-process-email-outbox")
    @click.option("--batch-size", default=25, type=click.IntRange(1, 100))
    def notifications_process_email_outbox(batch_size: int) -> None:
        """Deliver explicitly queued EMAIL notifications over configured secure SMTP."""
        from itoms.services.notifications import NotificationError, process_email_outbox_batch
        try:
            sent = process_email_outbox_batch(batch_size=batch_size)
        except NotificationError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Sent {sent} email notification(s).")

    @app.cli.command("notifications-recover-outbox")
    @click.option("--stale-after", default=300, type=click.IntRange(60, 86400))
    def notifications_recover_outbox(stale_after: int) -> None:
        """Recover abandoned notification worker claims."""
        from itoms.services.notifications import recover_stale_outbox
        result = recover_stale_outbox(stale_after_seconds=stale_after)
        click.echo(
            f"Recovered {result['recovered']} item(s); "
            f"dead-lettered {result['dead_lettered']} item(s)."
        )

    @app.cli.command("notifications-replay-outbox")
    @click.argument("outbox_id", type=click.IntRange(1))
    @click.option("--actor-employee-id", required=True, type=click.IntRange(1))
    def notifications_replay_outbox(outbox_id: int, actor_employee_id: int) -> None:
        """Replay one dead-lettered item after checking the actor's explicit permission."""
        from itoms.services.notifications import NotificationError, replay_dead_letter
        try:
            replay_dead_letter(actor_employee_id=actor_employee_id, outbox_id=outbox_id)
        except NotificationError as exc:
            raise click.ClickException(str(exc)) from exc
        click.echo(f"Outbox item {outbox_id} queued for replay.")

    @app.cli.command("documents-retry-pending-deletions")
    @click.option("--batch-size", default=25, type=click.IntRange(1, 100))
    def documents_retry_pending_deletions(batch_size: int) -> None:
        """Retry cleanup for approved document deletions blocked by filesystem errors."""
        from itoms.services.documents import retry_pending_document_deletions
        result = retry_pending_document_deletions(batch_size=batch_size)
        click.echo(
            f"Completed {result['completed']} deletion(s); "
            f"{result['failed']} still blocked; {result['skipped']} already completed elsewhere."
        )

    @app.cli.command("db-migrate")
    def db_migrate() -> None:
        """Apply pending SQL migrations."""
        from itoms.db.migrations.runner import apply_migrations
        applied = apply_migrations()
        if applied:
            click.echo("Applied: " + ", ".join(applied))
        else:
            click.echo("Database is up to date.")
