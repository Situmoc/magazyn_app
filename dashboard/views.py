# dashboard/views.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, F, Count, Avg
from django.db.models.functions import TruncDay
from datetime import datetime, timedelta
from sales.models import Order, OrderItem
from products.models import Variant
from clients.models import Client

@login_required
def dashboard_view(request):
    # --- Filtrowanie Czasowe ---
    today = datetime.now().date()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_month = today.replace(day=1)

    # Bierzemy pod uwagę tylko zamówienia, które nie są już szkicami
    active_orders = Order.objects.exclude(status='draft')

    # --- Obliczenia KPI ---
    
    # Przychód (Dzień / Tydzień / Miesiąc)
    # Używamy .annotate() do obliczenia sumy dla każdego zamówienia, a potem .aggregate() do zsumowania tych sum.
    revenue_today = active_orders.filter(order_date=today).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(total_revenue=Sum('total'))['total_revenue'] or 0

    revenue_week = active_orders.filter(order_date__gte=start_of_week).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(total_revenue=Sum('total'))['total_revenue'] or 0

    revenue_month = active_orders.filter(order_date__gte=start_of_month).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(total_revenue=Sum('total'))['total_revenue'] or 0

    # Liczba nowych zamówień (dzisiaj)
    new_orders_count = active_orders.filter(order_date=today).count()

    # Średnia wartość zamówienia (w tym miesiącu)
    avg_order_value = active_orders.filter(order_date__gte=start_of_month).annotate(
        total=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).aggregate(avg_value=Avg('total'))['avg_value'] or 0

    # Top 5 produktów (wg sprzedanej ilości w tym miesiącu)
    top_products = Variant.objects.filter(
        orderitem__order__order_date__gte=start_of_month,
        orderitem__order__status__in=['confirmed', 'in_production', 'ready', 'sent', 'invoiced']
    ).annotate(
        total_sold=Sum('orderitem__quantity')
    ).order_by('-total_sold')[:5]

    # Top 5 klientów (wg wydatków w tym miesiącu)
    top_clients = Client.objects.filter(
        order__order_date__gte=start_of_month,
        order__status__in=['confirmed', 'in_production', 'ready', 'sent', 'invoiced']
    ).annotate(
        total_spent=Sum(F('order__items__quantity') * F('order__items__unit_price_net'))
    ).order_by('-total_spent')[:5]

    # --- Dane do Wykresu (przychód z ostatnich 7 dni) ---
    seven_days_ago = today - timedelta(days=6)
    revenue_by_day = active_orders.filter(order_date__gte=seven_days_ago).annotate(
        day=TruncDay('order_date')
    ).values('day').annotate(
        daily_revenue=Sum(F('items__quantity') * F('items__unit_price_net'))
    ).order_by('day')

    # Formatujemy dane dla Chart.js
    chart_labels = [d['day'].strftime('%d-%m') for d in revenue_by_day]
    chart_data = [float(d['daily_revenue']) for d in revenue_by_day]

    context = {
        'revenue_today': revenue_today,
        'revenue_week': revenue_week,
        'revenue_month': revenue_month,
        'new_orders_count': new_orders_count,
        'avg_order_value': avg_order_value,
        'top_products': top_products,
        'top_clients': top_clients,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
    }
    return render(request, 'dashboard/dashboard.html', context)