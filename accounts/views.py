from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.views.generic import FormView

from .forms import SignupForm
from .permissions import is_organizer


class SignupView(FormView):
    template_name = 'accounts/signup.html'
    form_class = SignupForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        login(self.request, form.save())
        return redirect('dashboard')


@login_required
def dashboard(request):
    return redirect('organizer_dashboard' if is_organizer(request.user) else 'student_dashboard')
