# dashboard/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, Count, Avg
from django.db.models.functions import TruncDay
from datetime import datetime, timedelta
from sales.models import Quote
from products.models import Variant
import json

@login_required
def dashboard_view(request):
    # --- Filtrowanie Czasowe ---
    today = datetime.now().date()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_month = today.replace(day=1)

    # Bierzemy pod uwagę wszystkie wyceny
    active_quotes = Quote.objects.all()

    # --- Obliczenia KPI (oparte na wycenach) ---
    
    # Wartość wycen (Dzień / Tydzień / Miesiąc)
    revenue_today = active_quotes.filter(quote_date=today).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(total_revenue=Sum('total'))['total_revenue'] or 0

    revenue_week = active_quotes.filter(quote_date__gte=start_of_week).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(total_revenue=Sum('total'))['total_revenue'] or 0

    revenue_month = active_quotes.filter(quote_date__gte=start_of_month).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(total_revenue=Sum('total'))['total_revenue'] or 0

    # Liczba nowych wycen (dzisiaj)
    new_quotes_count = active_quotes.filter(quote_date=today).count()

    # Średnia wartość wyceny (w tym miesiącu)
    avg_quote_value = active_quotes.filter(quote_date__gte=start_of_month).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(avg_value=Avg('total'))['avg_value'] or 0

    # Top 5 produktów (wg ilości w wycenach w tym miesiącu)
    top_products = Variant.objects.filter(
        quoteitem__quote__quote_date__gte=start_of_month,
    ).annotate(
        total_quoted=Sum('quoteitem__quantity')
    ).order_by('-total_quoted')[:5]

    # Top 5 klientów (wyłączone – moduł Klienci usunięty)
    top_clients = []

    # --- Dane do Wykresu (wartość wycen z ostatnich 7 dni) ---
    seven_days_ago = today - timedelta(days=6)
    revenue_by_day = active_quotes.filter(quote_date__gte=seven_days_ago).annotate(
        day=TruncDay('quote_date')
    ).values('day').annotate(
        daily_revenue=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).order_by('day')

    # Formatujemy dane dla Chart.js
    chart_labels_raw = [d['day'].strftime('%d-%m') for d in revenue_by_day]
    chart_data_raw = [float(d['daily_revenue'] or 0) for d in revenue_by_day]
    
    context = {
        'revenue_today': revenue_today,
        'revenue_week': revenue_week,
        'revenue_month': revenue_month,
        'new_quotes_count': new_quotes_count,
        'avg_quote_value': avg_quote_value,
        'top_products': top_products,
        'top_clients': top_clients,
        'chart_labels': json.dumps(chart_labels_raw),
        'chart_data': json.dumps(chart_data_raw),
    }
    return render(request, 'dashboard/dashboard.html', context)