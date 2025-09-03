# products/views.py
import csv
import io # Służy do traktowania danych z pamięci jak pliku
import os
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from .models import Product, Variant
from .forms import VariantForm, ProductForm

# Funkcja pomocnicza do czyszczenia wartości liczbowych
def _clean_decimal(value_str):
    """Czyści string i konwertuje go na Decimal. Obsługuje 'zł', '%', spacje, kropki i przecinki."""
    if not value_str:
        return Decimal('0.00')
    
    # Usuwamy niepotrzebne znaki
    cleaned_str = value_str.strip().replace("zł", "").replace("%", "").replace(" ", "")
    
    # Zamieniamy przecinek na kropkę dla spójności
    cleaned_str = cleaned_str.replace(",", ".")
    
    try:
        return Decimal(cleaned_str)
    except InvalidOperation:
        # Jeśli konwersja się nie uda, zwracamy 0
        return Decimal('0.00')


@login_required
def import_csv_view(request):
    # Jeśli metoda to POST, oznacza to, że formularz został wysłany
    if request.method == 'POST':
        csv_file = request.FILES.get('csv_file')

        # Sprawdzamy, czy plik został załączony
        if not csv_file:
            messages.error(request, "Nie załączono pliku.")
            return render(request, 'products/import_page.html')

        # Sprawdzamy, czy plik to na pewno CSV
        if not csv_file.name.endswith('.csv'):
            messages.error(request, "To nie jest plik CSV.")
            return render(request, 'products/import_page.html')

        # Używamy io.TextIOWrapper, aby poprawnie odczytać plik w pamięci z kodowaniem UTF-8
        data_set = csv_file.read().decode('UTF-8')
        io_string = io.StringIO(data_set)
        
        # Pomijamy nagłówek
        next(io_string) 

        try:
            # Używamy transakcji atomowej. Jeśli jakikolwiek wiersz się nie powiedzie,
            # cała operacja zostanie cofnięta. To chroni naszą bazę danych.
            with transaction.atomic():
                # Iterujemy po każdym wierszu w pliku CSV
                for column in csv.reader(io_string, delimiter=';', quotechar='"'):
                    # Tworzymy lub znajdujemy istniejący produkt na podstawie jego ID
                    product, created = Product.objects.get_or_create(
                        product_id=column[0],
                        defaults={
                            'name': column[4],
                            'manufacturer_code': column[6]
                        }
                    )

                    # Aktualizujemy lub tworzymy nowy wariant.
                    # Używamy `update_or_create`, aby móc ponownie importować ten sam plik w celu aktualizacji danych.
                    Variant.objects.update_or_create(
                        variant_id=column[1],
                        defaults={
                            'product': product,
                            'name': column[5],
                            'sku': column[2] if column[2] else f"brak-sku-{column[1]}",
                            'gtin_ean': column[3],
                            'total_cost_net': _clean_decimal(column[7]),
                            'storage_cost': _clean_decimal(column[8]),
                            # 'Koszt całkowity netto + koszt maganyzowania' (column[9]) jest polem obliczeniowym, więc go nie importujemy
                            'sale_price_net': _clean_decimal(column[10]),
                            'sale_price_gross': _clean_decimal(column[11]),
                            'percent_wholesale': _clean_decimal(column[12]),
                            'percent_dropship': _clean_decimal(column[13]),
                            'wholesale_sale_net': _clean_decimal(column[14]) if len(column) > 14 else _clean_decimal('0'),
                            'dropship_sale_net': _clean_decimal(column[15]) if len(column) > 15 else _clean_decimal('0'),
                            'wholesale_sale_gross': _clean_decimal(column[16]) if len(column) > 16 else _clean_decimal('0'),
                            'dropship_sale_gross': _clean_decimal(column[17]) if len(column) > 17 else _clean_decimal('0'),
                            'profit_net': _clean_decimal(column[18]) if len(column) > 18 else _clean_decimal('0'),
                        }
                    )
            
            messages.success(request, "Import zakończony sukcesem!")
        
        except Exception as e:
            # W razie jakiegokolwiek błędu, wyświetlamy go użytkownikowi
            messages.error(request, f"Wystąpił błąd podczas importu: {e}")

    # Jeśli metoda to GET (pierwsze wejście na stronę), po prostu renderujemy szablon
    return render(request, 'products/import_page.html')

# products/views.py
# ... (na górze zostają importy i poprzednie funkcje) ...
from django.db.models import Q # Potrzebne do złożonych zapytań (wyszukiwarka)


@login_required
def variant_list_view(request):
    from django.core.paginator import Paginator
    from django.db.models import Sum, Q, IntegerField, Case, When, Value
    from django.db.models.functions import Cast, Coalesce

    q = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'name')
    direction = request.GET.get('dir', 'asc')

    qs = Product.objects.annotate(
        # total_stock: suma stanów, NULL -> 0
        total_stock=Coalesce(Sum('variants__stock'), Value(0)),
        # product_id_int: numeryczna wersja ID (dla sortowania po liczbie)
        product_id_int=Case(
            When(product_id__regex=r'^\d+$', then=Cast('product_id', IntegerField())),
            default=Value(0),
            output_field=IntegerField(),
        ),
    )
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(product_id__icontains=q))
    order_fields = []
    if sort == 'id':
        order_fields = ['product_id_int', 'name']
    elif sort == 'stock':
        order_fields = ['total_stock', 'name']
    else:
        order_fields = ['name', 'product_id_int']

    # Zastosuj kierunek do pierwszego pola, pozostałe jako stabilne tie-breakery rosnąco
    first = order_fields[0]
    if direction == 'desc':
        first = f'-{first}'
    qs = qs.order_by(first, *order_fields[1:])

    paginator = Paginator(qs, 100)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = { 'page_obj': page_obj, 'query': q, 'sort': sort, 'dir': direction }

    if 'HX-Request' in request.headers and request.headers.get('HX-Target') == 'product-list-container':
        return render(request, 'products/_product_list.html', context)

    return render(request, 'products/variant_list.html', context)


@login_required
def inventory_management_view(request):
    if request.method == 'POST':
        # Iterujemy po wszystkich danych wysłanych w formularzu
        for key, value in request.POST.items():
            # Szukamy kluczy, które zaczynają się od "stock_"
            if key.startswith('stock_'):
                # Wyciągamy ID wariantu z klucza (np. z "stock_VAR001" -> "VAR001")
                variant_id = key.split('_')[1]
                try:
                    # Znajdujemy wariant w bazie
                    variant = Variant.objects.get(pk=variant_id)
                    # Ustawiamy nowy stan magazynowy (konwertując na liczbę)
                    variant.stock = int(value)
                    variant.save()
                except (Variant.DoesNotExist, ValueError):
                    # Ignorujemy błędy (np. jeśli ktoś zmodyfikuje ID wariantu)
                    continue
        messages.success(request, "Stany magazynowe zostały zaktualizowane.")
        # Przekierowujemy na tę samą stronę, aby uniknąć ponownego wysłania formularza
        return redirect('products:inventory_management')

    # Jeśli metoda to GET, po prostu pobieramy wszystkie warianty
    variants = Variant.objects.all().order_by('product__name', 'name')
    context = {
        'variants': variants
    }
    return render(request, 'products/inventory_management.html', context)

@login_required
def product_variants_view(request, product_id):
    from django.db.models import Sum
    product = Product.objects.filter(pk=product_id).annotate(total_stock=Sum('variants__stock')).first()
    variants = Variant.objects.filter(product_id=product_id)
    context = {
        'product': product, # <-- DODAJEMY PRODUKT DO KONTEKSTU
        'variants': variants
    }
    return render(request, 'products/_variant_rows.html', context)

@login_required
def product_row_view(request, pk):
    from django.db.models import Sum
    product = (
        Product.objects
        .filter(pk=pk)
        .annotate(total_stock=Sum('variants__stock'))
        .first()
    )
    return render(request, 'products/_product_row.html', { 'product': product })

@login_required
def variant_detail_view(request, pk):
    """
    Widok wywoływany przez HTMX. Zwraca kartę ze szczegółami
    dla konkretnego wariantu.
    """
    from decimal import Decimal
    variant = get_object_or_404(Variant, pk=pk)

    # Obliczenia fallback – jeśli brak wartości z CSV (0.00), wyliczamy z procentów
    def _rate(p: Decimal) -> Decimal:
        if p is None:
            return Decimal('0')
        # Jeśli w CSV procent jest w formie 30 (znaczy 30%), zamieniamy na 0.30
        return (p / Decimal('100')) if p > 1 else p

    r_wh = _rate(variant.percent_wholesale or Decimal('0'))
    r_ds = _rate(variant.percent_dropship or Decimal('0'))

    calc_wholesale_net = (variant.sale_price_net or Decimal('0')) * (Decimal('1') - r_wh)
    calc_wholesale_gross = (variant.sale_price_gross or Decimal('0')) * (Decimal('1') - r_wh)
    calc_dropship_net = (variant.sale_price_net or Decimal('0')) * (Decimal('1') - r_ds)
    calc_dropship_gross = (variant.sale_price_gross or Decimal('0')) * (Decimal('1') - r_ds)
    calc_profit_net = (variant.sale_price_net or Decimal('0')) - ((variant.total_cost_net or Decimal('0')) + (variant.storage_cost or Decimal('0')))

    def _pick(db_value: Decimal, fallback: Decimal) -> Decimal:
        try:
            return db_value if db_value and db_value != Decimal('0') else fallback
        except Exception:
            return fallback

    computed = {
        'wholesale_sale_net': _pick(variant.wholesale_sale_net, calc_wholesale_net),
        'wholesale_sale_gross': _pick(variant.wholesale_sale_gross, calc_wholesale_gross),
        'dropship_sale_net': _pick(variant.dropship_sale_net, calc_dropship_net),
        'dropship_sale_gross': _pick(variant.dropship_sale_gross, calc_dropship_gross),
        'profit_net': _pick(variant.profit_net, calc_profit_net),
    }

    return render(request, 'products/_variant_details.html', {'variant': variant, 'computed': computed})

@login_required
def variant_update_view(request, pk):
    variant = get_object_or_404(Variant, pk=pk)
    if request.method == 'POST':
        form = VariantForm(request.POST, instance=variant)
        if form.is_valid():
            form.save()
            return redirect('products:variant_list') # Wróć do listy po zapisaniu
    else:
        form = VariantForm(instance=variant)
    
    context = {
        'form': form,
        'variant': variant
    }
    return render(request, 'products/variant_form.html', context)

@login_required
def variant_delete_view(request, pk):
    variant = get_object_or_404(Variant, pk=pk)
    if request.method == 'POST':
        variant.delete()
        return redirect('products:variant_list') # Wróć do listy po usunięciu
    
    context = {
        'variant': variant
    }
    return render(request, 'products/variant_confirm_delete.html', context)

@login_required
def variant_create_view(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if request.method == 'POST':
        form = VariantForm(request.POST)
        if form.is_valid():
            variant = form.save(commit=False)
            variant.product = product
            # Musimy ręcznie stworzyć unikalne ID wariantu.
            # Prosta metoda: SKU + losowy ciąg znaków.
            # W prawdziwym systemie mogłoby to być bardziej złożone.
            variant.variant_id = f"VAR-{variant.sku}-{os.urandom(4).hex()}"
            variant.save()
            return redirect('products:variant_list')
    else:
        form = VariantForm()
    
    context = {
        'form': form,
        'product': product
    }
    # Użyjemy tego samego szablonu co do edycji
    return render(request, 'products/variant_form.html', context)

@login_required
def product_create_view(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('products:variant_list')
    else:
        form = ProductForm()
    return render(request, 'products/product_form.html', {'form': form})

@login_required
def product_update_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            return redirect('products:variant_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'products/product_form.html', {'form': form, 'product': product})