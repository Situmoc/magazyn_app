from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.contrib import messages

from .models import Invitation


@require_http_methods(["GET", "POST"])
def register_with_invite(request):
    """Rejestracja użytkownika na podstawie ważnego zaproszenia (tokenu)."""
    token = request.GET.get("token") or request.POST.get("token")
    invitation = None

    if token:
        try:
            invitation = Invitation.objects.get(code=token)
        except Invitation.DoesNotExist:
            invitation = None

    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if not invitation:
            form.add_error(None, "Nieprawidłowy token zaproszenia.")
        elif not invitation.can_use():
            form.add_error(None, "Zaproszenie jest nieaktywne lub wygasło.")

        if form.is_valid() and invitation and invitation.can_use():
            user: User = form.save()
            # oznacz użycie zaproszenia
            invitation.mark_used(user=user)
            messages.success(request, "Konto zostało utworzone. Możesz się zalogować.")
            # opcjonalnie: automatyczne logowanie
            login(request, user)
            return redirect(reverse("dashboard:main"))
    else:
        form = UserCreationForm()

    context = {
        "form": form,
        "token": token,
        "invitation": invitation,
    }
    return render(request, "registration/register_invite.html", context)
