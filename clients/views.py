# clients/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.forms import ModelForm
from .models import Client

# Formularz Django oparty na naszym modelu
class ClientForm(ModelForm):
    class Meta:
        model = Client
        fields = '__all__' # Użyj wszystkich pól z modelu

# Widok listy klientów (Read)
@login_required
def client_list(request):
    clients = Client.objects.all()
    return render(request, 'clients/client_list.html', {'clients': clients})

# Widok tworzenia klienta (Create)
@login_required
def client_create(request):
    form = ClientForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('clients:client_list')
    return render(request, 'clients/client_form.html', {'form': form})

# Widok aktualizacji klienta (Update)
@login_required
def client_update(request, pk):
    client = get_object_or_404(Client, pk=pk)
    form = ClientForm(request.POST or None, instance=client)
    if form.is_valid():
        form.save()
        return redirect('clients:client_list')
    return render(request, 'clients/client_form.html', {'form': form})

# Widok usuwania klienta (Delete)
@login_required
def client_delete(request, pk):
    client = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        client.delete()
        return redirect('clients:client_list')
    return render(request, 'clients/client_confirm_delete.html', {'object': client})