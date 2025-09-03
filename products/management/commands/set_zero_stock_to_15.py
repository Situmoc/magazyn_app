from django.core.management.base import BaseCommand
from products.models import Variant

class Command(BaseCommand):
    help = "Ustawia stan wszystkich wariantów ze stanem 0 na 15."

    def handle(self, *args, **options):
        qs = Variant.objects.filter(stock=0)
        count = qs.count()
        updated = qs.update(stock=15)
        self.stdout.write(self.style.SUCCESS(f"Znaleziono {count} wariantów ze stanem 0. Zaktualizowano: {updated}."))
