from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Invitation


class Command(BaseCommand):
    help = "Tworzy zaproszenie i drukuje token. Opcje: --days, --uses, --note"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=7)
        parser.add_argument("--uses", type=int, default=1)
        parser.add_argument("--note", type=str, default="")

    def handle(self, *args, **options):
        code = Invitation.generate_code()
        inv = Invitation.objects.create(
            code=code,
            expires_at=timezone.now() + timezone.timedelta(days=options["days"]),
            max_uses=options["uses"],
            note=options["note"],
        )
        self.stdout.write(self.style.SUCCESS(f"Token: {inv.code}"))
        self.stdout.write(f"Ważny do: {inv.expires_at}, użycia: {inv.uses}/{inv.max_uses}")
