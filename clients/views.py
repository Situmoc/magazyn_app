from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
import csv

from .models import Client
from .forms import ClientForm


@login_required
def client_list(request):
	q = request.GET.get('q', '').strip()
	sort = request.GET.get('sort', 'name')
	direction = request.GET.get('dir', 'asc')
	ordering = sort if direction == 'asc' else f'-{sort}'

	qs = Client.objects.all()
	if q:
		qs = qs.filter(
			Q(name__icontains=q) | Q(nip__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) | Q(city__icontains=q)
		)
	try:
		qs = qs.order_by(ordering)
	except Exception:
		qs = qs.order_by('name')

	paginator = Paginator(qs, 20)
	page_obj = paginator.get_page(request.GET.get('page'))

	# Prawy panel: wybrany klient (opcjonalnie przez ?selected=ID)
	selected_id = request.GET.get('selected')
	selected = None
	if selected_id:
		selected = Client.objects.filter(pk=selected_id).first()

	return render(request, 'clients/client_list.html', {
		'page_obj': page_obj,
		'q': q,
		'sort': sort,
		'direction': direction,
		'selected': selected,
	})


@login_required
@require_http_methods(["GET", "POST"])
def client_create(request):
	if request.method == 'POST':
		form = ClientForm(request.POST)
		if form.is_valid():
			obj = form.save()
			from core.models import EventLog
			EventLog.objects.create(
				user=request.user if request.user.is_authenticated else None,
				action='create',
				object_type='Client',
				object_id=str(obj.pk),
				object_repr=str(obj),
				details=f"Utworzono klienta: {obj}"
			)
			return redirect('clients:list')
	else:
		form = ClientForm()
	return render(request, 'clients/client_form.html', {'form': form, 'create': True})


@login_required
@require_http_methods(["GET", "POST"])
def client_update(request, pk):
	obj = get_object_or_404(Client, pk=pk)
	if request.method == 'POST':
		form = ClientForm(request.POST, instance=obj)
		if form.is_valid():
			form.save()
			return redirect('clients:list')
	else:
		form = ClientForm(instance=obj)
	return render(request, 'clients/client_form.html', {'form': form, 'create': False, 'obj': obj})


@login_required
@require_http_methods(["POST", "GET"])
def client_delete(request, pk):
	obj = get_object_or_404(Client, pk=pk)
	if request.method == 'POST':
		from core.models import EventLog
		EventLog.objects.create(
			user=request.user if request.user.is_authenticated else None,
			action='delete',
			object_type='Client',
			object_id=str(obj.pk),
			object_repr=str(obj),
			details=f"Usunięto klienta: {obj}"
		)
		obj.delete()
		return redirect('clients:list')
	return render(request, 'clients/client_confirm_delete.html', {'obj': obj})


@login_required
def client_autocomplete(request):
	term = request.GET.get('term', '').strip()
	results = []
	if term:
		for c in Client.objects.filter(Q(name__icontains=term) | Q(nip__icontains=term)).order_by('name')[:20]:
				street = (c.street or '').strip()
				building = (c.building_no or '').strip()
				apt = (c.apartment_no or '').strip()
				postal = (c.postal_code or '').strip()
				city = (c.city or '').strip()
				country = (c.country or '').strip()
				addr = f"{street} {building}{('/' + apt) if apt else ''}, {postal} {city}, {country}".strip(', ').strip()
				results.append({
					'id': c.id,
					'label': f"{c.name} (NIP: {c.nip})",
					'value': c.name,
					'nip': c.nip,
					'email': c.email,
					'phone': c.phone,
					'address': addr,
				})
	return JsonResponse(results, safe=False)


@login_required
def client_export_csv(request):
	response = HttpResponse(content_type='text/csv; charset=utf-8')
	response['Content-Disposition'] = 'attachment; filename="clients.csv"'
	writer = csv.writer(response)
	writer.writerow([
		'name', 'nip', 'vat_eu', 'regon', 'email', 'phone',
		'street', 'building_no', 'apartment_no', 'postal_code', 'city', 'country',
	])
	for c in Client.objects.all().order_by('name'):
			writer.writerow([
				c.name,
				c.nip,
				c.vat_eu,
				c.regon or '',
				c.email,
				c.phone,
				c.street or '',
				c.building_no or '',
				c.apartment_no or '',
				c.postal_code or '',
				c.city or '',
				c.country or '',
			])
	return response