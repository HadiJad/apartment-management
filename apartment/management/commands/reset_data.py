"""
Privacy helper: delete every client record and uploaded file.

Typical use cases:

* Prepare a fresh installation for a new building.
* Remove personal data before handing a server to someone else.
* Sanitize a copy of the project before publishing / sharing it.

Examples:

    python manage.py reset_data --yes
    python manage.py reset_data --yes --keep-users
    python manage.py reset_data --yes --keep-users --keep-media

WARNING: this command is irreversible. Take a backup first if the data is
still needed:

    python manage.py dumpdata --natural-foreign --natural-primary \
        --exclude contenttypes --exclude auth.permission \
        --indent 2 > backup.json
    cp db.sqlite3 db.sqlite3.backup
    tar -czf media-backup.tar.gz media/
"""

from pathlib import Path

from django.conf import settings
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apartment.models import (
    BuildingExpense,
    Transaction,
    Unit,
    UnitExpenseShare,
    UnitMonthlyCharge,
)

LEGACY_TABLES = ("unit_share_details",)


class Command(BaseCommand):
    help = (
        "Delete all apartment/client data, sessions, admin log entries and "
        "(optionally) uploaded media files. Keeps the database schema."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Do not ask for confirmation (required in non-interactive shells).",
        )
        parser.add_argument(
            "--keep-users",
            action="store_true",
            help="Keep user accounts (staff/residents).",
        )
        parser.add_argument(
            "--keep-media",
            action="store_true",
            help="Keep files under MEDIA_ROOT.",
        )
        parser.add_argument(
            "--no-vacuum",
            action="store_true",
            help="Do not VACUUM the SQLite database (faster, file stays large).",
        )

    def handle(self, *args, **options):
        counts = {
            "transactions": Transaction.objects.count(),
            "expense shares": UnitExpenseShare.objects.count(),
            "monthly charges": UnitMonthlyCharge.objects.count(),
            "building expenses": BuildingExpense.objects.count(),
            "units": Unit.objects.count(),
            "users": get_user_model().objects.count(),
            "sessions": Session.objects.count(),
            "admin log entries": LogEntry.objects.count(),
        }

        self.stdout.write("The following data will be deleted:")
        for label, value in counts.items():
            self.stdout.write(f"  - {label}: {value}")

        if not options["keep_media"]:
            media_files = self._count_media_files()
            self.stdout.write(f"  - media files: {media_files}")

        if not options["yes"]:
            self.stdout.write(
                self.style.WARNING(
                    "This operation is irreversible. "
                    'Type "DELETE" to continue: '
                ),
                ending="",
            )
            try:
                answer = input().strip()
            except EOFError:
                answer = ""
            if answer != "DELETE":
                raise CommandError("Aborted. Nothing was deleted.")

        with transaction.atomic():
            # Delete payments first because they protect debts.
            Transaction.objects.all().delete()
            UnitExpenseShare.objects.all().delete()
            UnitMonthlyCharge.objects.all().delete()
            BuildingExpense.objects.all().delete()
            Unit.objects.all().delete()

            LogEntry.objects.all().delete()
            Session.objects.all().delete()

            if not options["keep_users"]:
                get_user_model().objects.all().delete()

        self._drop_legacy_tables()

        if not options["keep_media"]:
            removed = self._clear_media()
            self.stdout.write(f"Removed {removed} media file(s).")

        if not options["no_vacuum"] and connection.vendor == "sqlite":
            self.stdout.write("Vacuuming SQLite database...")
            with connection.cursor() as cursor:
                try:
                    cursor.execute("DELETE FROM sqlite_sequence")
                except Exception:
                    pass
                cursor.execute("VACUUM")

        self.stdout.write(self.style.SUCCESS("All selected data was deleted."))

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _media_root(self) -> Path:
        return Path(settings.MEDIA_ROOT).resolve()

    def _count_media_files(self) -> int:
        root = self._media_root()
        if not root.exists():
            return 0
        return sum(1 for path in root.rglob("*") if path.is_file())

    def _clear_media(self) -> int:
        root = self._media_root()
        if not root.exists():
            root.mkdir(parents=True, exist_ok=True)
            (root / ".gitkeep").touch()
            return 0

        removed = 0
        for path in root.rglob("*"):
            if path.is_file():
                path.unlink()
                removed += 1

        # Remove now-empty directories (deepest first), keep MEDIA_ROOT.
        for path in sorted(
            (p for p in root.rglob("*") if p.is_dir()),
            key=lambda p: len(p.parts),
            reverse=True,
        ):
            try:
                path.rmdir()
            except OSError:
                pass

        (root / ".gitkeep").touch()
        return removed

    def _drop_legacy_tables(self) -> None:
        existing = set(connection.introspection.table_names())
        for table in LEGACY_TABLES:
            if table in existing:
                with connection.cursor() as cursor:
                    cursor.execute(f'DROP TABLE IF EXISTS "{table}"')
                self.stdout.write(f"Dropped legacy table: {table}")
