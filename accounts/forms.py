from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import Profile


class BootstrapFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            field.widget.attrs['class'] = css


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    pass


class SignupForm(BootstrapFormMixin, UserCreationForm):
    # No role field on purpose: only an admin grants organizer access.
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    # max_length mirrors Profile: create() skips validation and SQLite ignores lengths.
    department = forms.CharField(max_length=100)
    phone = forms.CharField(max_length=15, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']

    def save(self):
        # Hash outside the transaction: it is slow, and the transaction holds SQLite's write lock.
        user = super().save(commit=False)
        with transaction.atomic():
            user.save()
            Profile.objects.create(user=user, department=self.cleaned_data['department'],
                                   phone=self.cleaned_data['phone'])
        return user
