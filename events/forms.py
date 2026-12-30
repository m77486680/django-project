from datetime import datetime

from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin

from .models import Event, Registration

MAX_BANNER_BYTES = 2 * 1024 * 1024


class EventForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'category', 'date', 'time', 'venue', 'capacity',
                  'registration_deadline', 'banner', 'status']
        # Explicit formats: browsers show a blank input for any other format.
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'registration_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        }

    def clean_capacity(self):
        capacity = self.cleaned_data['capacity']
        if self.instance.pk:
            taken = self.instance.registrations.filter(status=Registration.Status.REGISTERED).count()
            if capacity < taken:
                raise forms.ValidationError(f'{taken} students are already registered.')
        return capacity

    def clean_banner(self):
        banner = self.cleaned_data['banner']
        if 'banner' in self.files and banner and banner.size > MAX_BANNER_BYTES:
            raise forms.ValidationError('The banner must be 2 MB or smaller.')
        return banner

    def clean(self):
        data = super().clean()
        date, time = data.get('date'), data.get('time')
        # Only when changed, so past events stay editable.
        if date and time and {'date', 'time'} & set(self.changed_data):
            if timezone.make_aware(datetime.combine(date, time)) < timezone.now():
                self.add_error('date', 'The event cannot start in the past.')
        return data
