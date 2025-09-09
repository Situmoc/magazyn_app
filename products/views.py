# products/views.py
import csv
import io  # Służy do traktowania danych z pamięci jak pliku
import json
import os
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction, IntegrityError
from django.db.models import Sum, Q, IntegerField, Case, When, Value, Prefetch
from django.db.models.functions import Cast, Coalesce
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from core.models import EventLog

from .forms import VariantForm, ProductForm
from .models import Product, Variant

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


@login_required
def variant_list_view(request):
    q = request.GET.get('q', '').strip()
    # sortowanie: GET > cookie > domyślne
    sort = request.GET.get('sort') or request.COOKIES.get('list_sort', 'name')
    direction = request.GET.get('dir') or request.COOKIES.get('list_dir', 'asc')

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
    # OPTYMALIZACJA: dodane prefetch_related dla wariantów
    qs = qs.prefetch_related('variants').order_by(first, *order_fields[1:])

    # Niski stan: jeśli jakikolwiek wariant danego produktu ma < 10
    # Lista wariantów poniżej progu (<10) w przefiltrowanym zbiorze produktów
    low_variants = Variant.objects.filter(stock__lt=10, product__in=qs).select_related('product')
    low_stock_count = low_variants.count()
    low_stock_items = [
        {
            'vid': v.pk,
            'pid': v.product_id,
            'pname': v.product.name,
            'vname': v.name,
            'sku': v.sku,
            'stock': v.stock,
        }
        for v in low_variants
    ]

    paginator = Paginator(qs, 100)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': q,
        'sort': sort,
        'dir': direction,
        'low_stock_count': low_stock_count,
        'low_stock_items': low_stock_items,
    }

    if 'HX-Request' in request.headers and request.headers.get('HX-Target') == 'product-list-container':
        resp = render(request, 'products/_product_list.html', context)
        # zapisz preferencje w cookie (wspólne dla list)
        resp.set_cookie('list_sort', sort, max_age=60*60*24*180)  # 180 dni
        resp.set_cookie('list_dir', direction, max_age=60*60*24*180)
        return resp

    resp = render(request, 'products/variant_list.html', context)
    resp.set_cookie('list_sort', sort, max_age=60*60*24*180)
    resp.set_cookie('list_dir', direction, max_age=60*60*24*180)
    return resp


@login_required
def inventory_management_view(request):
    """
    Lista stanów magazynowych z funkcjami jak w Katalogu: wyszukiwanie, sortowanie, expander wariantów.
    Dodatkowo globalny formularz do zapisu ilości (pełne wartości całkowite).
    """
    # Obsługa zapisu stanów (POST)
    if request.method == 'POST':
        updated = 0
        for key, value in request.POST.items():
            if key.startswith('stock_'):
                variant_id = key.split('_', 1)[1]
                try:
                    v = Variant.objects.get(pk=variant_id)
                    old_stock = v.stock
                    new_stock = max(0, int(str(value).strip() or 0))
                    v.stock = new_stock
                    v.save(update_fields=['stock'])
                    
                    # LOGOWANIE ZMIANY STANU
                    if old_stock != new_stock:
                        EventLog.objects.create(
                            user=request.user if request.user.is_authenticated else None,
                            action='stock_change',
                            object_type='Variant',
                            object_id=str(v.pk),
                            object_repr=f"{v.product.name} - {v.name}",
                            details=f"Stan magazynowy zmieniony z {old_stock} na {new_stock}"
                        )
                    
                    updated += 1
                except (Variant.DoesNotExist, ValueError):
                    continue
            elif key.startswith('product_stock_'):
                # Obsługa produktów bez wariantów – tworzymy/aktualizujemy wariant domyślny
                try:
                    pid = int(key.split('_', 2)[2])
                    product = Product.objects.get(pk=pid)
                    qty = max(0, int(str(value).strip() or 0))
                    default_vid = f'DEFAULT-{product.pk}'
                    default_sku = f'DEFAULT-SKU-{product.pk}'
                    v, _created = Variant.objects.get_or_create(
                        product=product,
                        variant_id=default_vid,
                        defaults={
                            'name': 'Domyślny',
                            'sku': default_sku,
                            'gtin_ean': '',
                        }
                    )
                    old_stock = v.stock
                    new_stock = qty
                    v.stock = new_stock
                    v.save(update_fields=['stock'])
                    
                    # LOGOWANIE ZMIANY STANU
                    if old_stock != new_stock:
                        EventLog.objects.create(
                            user=request.user if request.user.is_authenticated else None,
                            action='stock_change',
                            object_type='Product',
                            object_id=str(product.pk),
                            object_repr=f"{product.name}",
                            details=f"Stan magazynowy zmieniony z {old_stock} na {new_stock} (wariant domyślny)"
                        )
                    
                    updated += 1
                except (Product.DoesNotExist, ValueError):
                    continue
        if updated:
            messages.success(request, f"Zapisano {updated} zmian stanu.")
        return redirect('products:inventory_management')

    # GET: lista jak w katalogu, ale bez panelu szczegółów
    q = request.GET.get('q', '').strip()
    # sortowanie: GET > cookie > domyślne
    sort = request.GET.get('sort') or request.COOKIES.get('list_sort', 'name')
    direction = request.GET.get('dir') or request.COOKIES.get('list_dir', 'asc')

    qs = Product.objects.annotate(
        total_stock=Coalesce(Sum('variants__stock'), Value(0)),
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

    first = order_fields[0]
    if direction == 'desc':
        first = f'-{first}'
    qs = qs.order_by(first, *order_fields[1:])

    # Niski stan: jeśli jakikolwiek wariant danego produktu ma < 10
    # Lista wariantów poniżej progu (<10) w przefiltrowanym zbiorze produktów (nie tylko na bieżącej stronie)
    low_variants = Variant.objects.filter(stock__lt=10, product__in=qs).select_related('product')
    low_stock_count = low_variants.count()
    low_stock_items = [
        {
            'vid': v.pk,
            'pid': v.product_id,
            'pname': v.product.name,
            'vname': v.name,
            'sku': v.sku,
            'stock': v.stock,
        }
        for v in low_variants
    ]

    paginator = Paginator(qs, 100)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'query': q,
        'sort': sort,
        'dir': direction,
        'low_stock_count': low_stock_count,
        'low_stock_items_json': json.dumps(low_stock_items, ensure_ascii=False),
    }

    if 'HX-Request' in request.headers and request.headers.get('HX-Target') == 'inventory-list-container':
        resp = render(request, 'products/_inventory_product_list.html', context)
        resp.set_cookie('list_sort', sort, max_age=60*60*24*180)
        resp.set_cookie('list_dir', direction, max_age=60*60*24*180)
        return resp

    resp = render(request, 'products/inventory_list.html', context)
    resp.set_cookie('list_sort', sort, max_age=60*60*24*180)
    resp.set_cookie('list_dir', direction, max_age=60*60*24*180)
    return resp

@login_required
def product_variants_view(request, product_id):
    product = Product.objects.filter(pk=product_id).annotate(total_stock=Sum('variants__stock')).first()
    variants = Variant.objects.filter(product_id=product_id)
    context = {
        'product': product, # <-- DODAJEMY PRODUKT DO KONTEKSTU
        'variants': variants
    }
    return render(request, 'products/_variant_rows.html', context)

@login_required
def product_row_view(request, pk):
    product = (
        Product.objects
        .filter(pk=pk)
        .annotate(total_stock=Sum('variants__stock'))
        .first()
    )
    return render(request, 'products/_product_row.html', { 'product': product })

@login_required
def inventory_product_variants_view(request, product_id):
    """Wiersze wariantów dla widoku stanów magazynowych (z polami input)."""
    product = Product.objects.filter(pk=product_id).annotate(total_stock=Sum('variants__stock')).first()
    variants = Variant.objects.filter(product_id=product_id)
    context = { 'product': product, 'variants': variants }
    return render(request, 'products/_inventory_variant_rows.html', context)

@login_required
def inventory_product_row_view(request, pk):
    product = (
        Product.objects
        .filter(pk=pk)
        .annotate(total_stock=Sum('variants__stock'))
        .first()
    )
    return render(request, 'products/_inventory_product_row.html', { 'product': product })

@login_required
@require_POST
def inventory_variant_stock_update_view(request, pk):
    """Aktualizuje stan pojedynczego wariantu (auto-zapis z widoku stanów)."""
    variant = get_object_or_404(Variant, pk=pk)
    raw = request.POST.get('stock', '0')
    try:
        val = max(0, int(str(raw).strip() or 0))
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'invalid_value'}, status=400)

    # Zapis tylko gdy zmieniono, ale i tak bezpiecznie ustawiamy i zapisujemy
    old_stock = variant.stock
    variant.stock = val
    variant.save(update_fields=['stock'])
    
    # LOGOWANIE ZMIANY STANU
    if old_stock != val:
        EventLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='update',
            object_type='Variant Stock',
            object_id=str(variant.pk),
            object_repr=f"{variant.product.name} - {variant.name}",
            details=f"Stan magazynowy zmieniony z {old_stock} na {val} (AJAX)"
        )

    # Zwróć aktualną sumę dla produktu, by ewentualnie zsynchronizować header po stronie klienta
    total = Variant.objects.filter(product_id=variant.product_id).aggregate(s=Sum('stock'))['s'] or 0
    return JsonResponse({'ok': True, 'variant_id': variant.pk, 'stock': val, 'product_id': variant.product_id, 'total_stock': total})

@login_required
@require_POST
def inventory_product_stock_update_view(request, pk):
    """Aktualizuje stan produktu bez wariantów, tworząc wariant domyślny."""
    product = get_object_or_404(Product, pk=pk)
    raw = request.POST.get('stock', '0')
    try:
        val = max(0, int(str(raw).strip() or 0))
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'invalid_value'}, status=400)

    default_vid = f'DEFAULT-{product.pk}'
    default_sku = f'DEFAULT-SKU-{product.pk}'
    v, _created = Variant.objects.get_or_create(
        product=product,
        variant_id=default_vid,
        defaults={
            'name': 'Domyślny',
            'sku': default_sku,
            'gtin_ean': '',
        }
    )
    old_stock = v.stock
    v.stock = val
    v.save(update_fields=['stock'])
    
    # LOGOWANIE ZMIANY STANU
    if old_stock != val:
        EventLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action='update',
            object_type='Product Stock',
            object_id=str(product.pk),
            object_repr=f"{product.name}",
            details=f"Stan magazynowy zmieniony z {old_stock} na {val} (AJAX, wariant domyślny)"
        )

    total = Variant.objects.filter(product_id=product.pk).aggregate(s=Sum('stock'))['s'] or 0
    return JsonResponse({'ok': True, 'product_id': product.pk, 'stock': val, 'total_stock': total})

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


@login_required
def low_stock_status_view(request):
    """Zwraca globalną liczbę wariantów ze stanem < 10 do paska bocznego (JSON)."""
    count = Variant.objects.filter(stock__lt=10).count()
    return JsonResponse({'count': count})
