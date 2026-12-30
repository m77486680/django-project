from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Event, Registration


@transaction.atomic
def register_student(student, event_pk):
    """Register, or raise ValidationError. The whole check-then-save holds the write lock."""
    # select_for_update is a no-op on SQLite (see transaction_mode); it locks the row elsewhere.
    event = get_object_or_404(Event.objects.published().select_for_update(), pk=event_pk)
    if not event.registration_open:
        raise ValidationError('Registration for this event is closed.')
    registration = (Registration.objects.filter(student=student, event=event).first()
                    or Registration(student=student, event=event))
    if registration.pk and registration.status == Registration.Status.REGISTERED:
        raise ValidationError('You are already registered for this event.')
    registration.status = Registration.Status.REGISTERED
    registration.registered_at = timezone.now()
    registration.full_clean()
    registration.save()
    return registration
