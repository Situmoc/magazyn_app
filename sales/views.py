# sales/views.py
import pdfkit
import os
from datetime import datetime
from datetime import date
from django.contrib import messages
from django.conf import settings
from django.http import HttpResponse, FileResponse
from django.template.loader import render_to_string
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db import transaction
from .models import Quote, Order, OrderItem
from products.models import Variant
from django.http import JsonResponse
from .forms import QuoteForm, QuoteItemFormSet
from clients.models import Client

@login_required
def quote_list(request):
    quotes = Quote.objects.all().order_by('-created_at')
    return render(request, 'sales/quote_list.html', {'quotes': quotes})

@login_required
def quote_detail(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    return render(request, 'sales/quote_detail.html', {'quote': quote})

@login_required
def quote_create(request):
    if request.method == 'POST':
        form = QuoteForm(request.POST)
        item_formset = QuoteItemFormSet(request.POST, prefix='items')
        if form.is_valid() and item_formset.is_valid():
            try:
                with transaction.atomic():
                    quote = form.save(commit=False)
                    # Jeśli wybrano tryb "nowy klient" (radio po stronie frontu), utwórz rekord klienta
                    client_mode = (request.POST.get('client_mode') or 'existing')
                    if client_mode == 'new' and not quote.client:
                        # Stwórz klienta z pól snapshot (NIP dozwolony pusty)
                        c = Client(
                            name=quote.client_name or '',
                            nip=quote.client_nip or '0000000000',
                            email=quote.client_email or 'brak@example.com',
                            phone=quote.client_phone or '',
                            street=None,
                            building_no=None,
                            apartment_no=None,
                            postal_code=None,
                            city=None,
                            country='Polska',
                        )
                        # Jeśli NIP jest pusty, ustaw unikalny placeholder aby spełnić constraint unique
                        if not quote.client_nip:
                            import uuid
                            c.nip = f"TEMP-{uuid.uuid4().hex[:10].upper()}"
                        try:
                            c.full_clean()
                        except Exception:
                            pass
                        c.save()
                        quote.client = c
                    # Snapshot danych klienta z wybranego Client, ale nie blokujemy pustego NIP
                    if quote.client and not quote.client_name:
                        c = quote.client
                        quote.client_name = c.name
                        quote.client_nip = c.nip or quote.client_nip
                        addr_parts = [c.street or '', c.building_no or '', c.apartment_no or '', c.postal_code or '', c.city or '', c.country or '']
                        quote.client_address = quote.client_address or ' '.join([p for p in addr_parts if p]).strip()
                        quote.client_email = quote.client_email or c.email
                        quote.client_phone = quote.client_phone or c.phone
                    # Wymuś domyślny VAT 23% dla PL
                    quote.save()
                    item_formset.instance = quote
                    item_formset.save()
                # Po zapisie przekieruj do szczegółów (stabilny przepływ); PDF do pobrania z poziomu szczegółów
                if request.headers.get('HX-Request'):
                    from django.urls import reverse
                    from django.http import JsonResponse
                    return JsonResponse({'hx-redirect': reverse('quotes:quote_detail', args=[quote.pk])})
                messages.success(request, "Wycena została zapisana. PDF możesz pobrać ze strony szczegółów wyceny.")
                return redirect('quotes:quote_detail', pk=quote.pk)
            except Exception as e:
                import traceback
                print("[quote_create] ERROR:", e)
                traceback.print_exc()
                if request.headers.get('HX-Request'):
                    return JsonResponse({'error': f"Wystąpił błąd podczas zapisu wyceny: {e}"}, status=400)
                else:
                    messages.error(request, f"Wystąpił błąd podczas zapisu wyceny: {e}")
        else:
            # Błędy walidacji formularza
            try:
                print('[quote_create] form.errors =', getattr(form, 'errors', None))
                print('[quote_create] form.non_field_errors =', getattr(form, 'non_field_errors', lambda: None)())
                # Zbierz błędy z formsetu i poszczególnych formularzy
                print('[quote_create] item_formset.non_form_errors =', getattr(item_formset, 'non_form_errors', lambda: None)())
                for idx, f in enumerate(getattr(item_formset, 'forms', []) or []):
                    try:
                        if f.errors:
                            print(f'[quote_create] item_formset.forms[{idx}].errors =', f.errors)
                        nfe = getattr(f, 'non_field_errors', lambda: [])()
                        if nfe:
                            print(f'[quote_create] item_formset.forms[{idx}].non_field_errors =', nfe)
                    except Exception as _fe:
                        print(f'[quote_create] error logging formset form[{idx}] errors:', _fe)
            except Exception as _log_e:
                print('[quote_create] error while logging form errors:', _log_e)
            if request.headers.get('HX-Request'):
                return JsonResponse({'error': "Formularz wyceny zawiera błędy. Popraw dane i spróbuj ponownie."}, status=400)
            else:
                messages.error(request, "Formularz wyceny zawiera błędy. Popraw dane i spróbuj ponownie.")
    else:
        form = QuoteForm()
        item_formset = QuoteItemFormSet(prefix='items')

    # Oblicz prawdziwy stan błędów (formset.errors to lista słowników i bywa prawdziwa nawet gdy są puste)
    try:
        has_item_errors = bool(getattr(item_formset, 'non_form_errors', lambda: [])()) \
            or bool(getattr(item_formset, 'management_form', None) and item_formset.management_form.errors) \
            or any(bool(getattr(f, 'errors', {})) or bool(getattr(f, 'non_field_errors', lambda: [])()) for f in (getattr(item_formset, 'forms', []) or []))
    except Exception:
        has_item_errors = False
    has_validation_errors = bool(getattr(form, 'errors', {})) or has_item_errors

    context = {
        'form': form,
        'item_formset': item_formset,
        'has_validation_errors': has_validation_errors,
    }
    return render(request, 'sales/quote_form.html', context)

@login_required
def generate_quote_pdf(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    
    # Ścieżka do folderu z wycenami z ustawień (konfigurowalna przez .env)
    quotes_dir = getattr(settings, 'QUOTES_DIR', os.path.join(settings.BASE_DIR, 'Wyceny'))
    
    # Utwórz foldery YYYY/MM, jeśli nie istnieją
    today = datetime.today()
    year_month_dir = os.path.join(quotes_dir, today.strftime('%Y'), today.strftime('%m'))
    os.makedirs(year_month_dir, exist_ok=True)
    
    # Zbuduj nazwę pliku
    filename = f"Q-{today.strftime('%Y%m%d')}-{quote.pk}.pdf"
    filepath = os.path.join(year_month_dir, filename)
    
    # Zbuduj absolutną ścieżkę do pliku logo
    # Używamy settings.BASE_DIR, aby mieć pewność, że ścieżka jest poprawna
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'img', 'logo.png')
    
    context = {
        'quote': quote,
        'logo_path': logo_path
    }
    
    # Renderuj szablon HTML do stringa
    html_string = render_to_string('sales/quote_pdf_template.html', context)
    
    # Opcje dla wkhtmltopdf
    options = {
        'encoding': "UTF-8",
        'enable-local-file-access': None # Ważne, aby pozwolić na dostęp do lokalnych plików (logo)
    }
    
    # Wygeneruj PDF z HTML i zapisz go do pliku
    pdfkit.from_string(html_string, filepath, options=options)
    
    # Zwróć prostą odpowiedź HTTP, informującą o sukcesie
    return HttpResponse(f"PDF został pomyślnie wygenerowany i zapisany w: {filepath}")

@login_required
def convert_quote_to_order(request, pk):
    quote = get_object_or_404(Quote, pk=pk)
    
    # Używamy transakcji, aby cała operacja była atomowa
    with transaction.atomic():
        # 1. Stwórz nowy obiekt Zamówienia – kopiujemy dane klienta tekstowe
        new_order = Order.objects.create(
            client_name=getattr(quote, 'client_name', None),
            quote=quote,
            order_date=date.today(),
        )
        
        # 2. Skopiuj wszystkie pozycje z wyceny do nowego zamówienia
        for item in quote.items.all():
            OrderItem.objects.create(
                order=new_order,
                variant=item.variant,
                quantity=item.quantity,
                unit_price_net=item.unit_price_net,
                vat_rate=item.vat_rate
            )
    
    # 3. Przekieruj użytkownika do szczegółów nowego zamówienia
    return redirect('sales:order_detail', pk=new_order.pk)

@login_required
def order_list(request):
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'sales/order_list.html', {'orders': orders})

@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in [choice[0] for choice in Order.STATUS_CHOICES]:
            old_status = order.status
            order.status = new_status
            
            # --- KLUCZOWA LOGIKA RUCHÓW MAGAZYNOWYCH ---
            # Zdejmujemy ze stanu TYLKO RAZ, gdy status zmienia się NA "w produkcji"
            # z wcześniejszego statusu (np. szkic lub potwierdzone).
            if new_status == 'in_production' and old_status != 'in_production':
                try:
                    with transaction.atomic():
                        for item in order.items.all():
                            variant = item.variant
                            if variant.stock < item.quantity:
                                # Jeśli brakuje towaru, rzucamy błąd, a transakcja zostanie cofnięta
                                raise Exception(f"Niewystarczający stan magazynowy dla {variant.name}. Brakuje {item.quantity - variant.stock} szt.")
                            
                            variant.stock -= item.quantity
                            variant.save()
                    
                    order.save()
                    messages.success(request, f"Status zmieniony. Stany magazynowe zostały zaktualizowane.")
                except Exception as e:
                    messages.error(request, f"Błąd: {e}")
            else:
                order.save()
                messages.success(request, "Status został zmieniony.")

            return redirect('sales:order_detail', pk=order.pk)

    return render(request, 'sales/order_detail.html', {'order': order})



@login_required
def client_quotes_view(request, client_id):
    # Funkcjonalność powiązana z modułem Klienci została usunięta
    from django.http import Http404
    raise Http404()


@login_required
def quote_create_for_client_view(request, client_id):
    # Funkcjonalność powiązana z modułem Klienci została usunięta
    from django.http import Http404
    raise Http404()


# --- API dla kreatora wyceny ---
@login_required
def variant_search(request):
    """Proste wyszukiwanie wariantów po nazwie produktu/wariantu lub SKU.
    Parametry: q (query), limit (domyślnie 20).
    Zwraca: [{id, label, sku, price_net}]
    """
    q = (request.GET.get('q') or '').strip()
    limit = int(request.GET.get('limit') or 20)
    qs = Variant.objects.select_related('product').filter(stock__gt=0)
    if q:
        from django.db.models import Q
        qs = qs.filter(
            Q(name__icontains=q) | Q(sku__icontains=q) | Q(product__name__icontains=q)
        )
    qs = qs.order_by('product__name', 'name')[:limit]
    data = []
    for v in qs:
        price = v.sale_price_net or v.wholesale_sale_net or v.dropship_sale_net or v.total_cost_net
        data.append({
            'id': v.pk,
            'label': f"{v.product.name} — {v.name} [SKU: {v.sku}]",
            'sku': v.sku,
            'price_net': str(price),
        })
    return JsonResponse({'results': data})


@login_required
def variant_pricing(request, pk):
    """Zwraca domyślną cenę netto i VAT dla wariantu."""
    v = get_object_or_404(Variant, pk=pk)
    price_list = (request.GET.get('list') or '').lower()
    if price_list == 'wholesale':
        price = v.wholesale_sale_net if v.wholesale_sale_net is not None else 0.00
    elif price_list == 'dropship':
        price = v.dropship_sale_net if v.dropship_sale_net is not None else 0.00
    elif price_list == 'netto' or price_list == '':
        price = v.sale_price_net if v.sale_price_net is not None else 0.00
    else:
        price = v.sale_price_net if v.sale_price_net is not None else 0.00
    vat = 23.0
    return JsonResponse({'id': v.pk, 'price_net': str(price), 'vat': vat})