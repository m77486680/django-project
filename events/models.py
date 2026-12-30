from datetime import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class EventQuerySet(models.QuerySet):
    def with_seats(self):
        registered = models.Count('registrations', filter=models.Q(registrations__status='registered'))
        # order_by: aggregate queries drop Meta.ordering.
        return (self.annotate(registered=registered)
                .annotate(seats_left=models.F('capacity') - models.F('registered'))
                .order_by('date', 'time'))

    def published(self):
        return self.filter(status='published')

    def upcoming(self):
        # localdate(): the UTC date is wrong for part of every day here.
        return self.published().filter(date__gte=timezone.localdate())


class Event(models.Model):
    objects = EventQuerySet.as_manager()

    class Category(models.TextChoices):
        TECHNICAL = 'technical', 'Technical'
        CULTURAL = 'cultural', 'Cultural'
        ACADEMIC = 'academic', 'Academic'
        EXTRACURRICULAR = 'extracurricular', 'Extracurricular'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        PUBLISHED = 'published', 'Published'
        CANCELLED = 'cancelled', 'Cancelled'

    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category)
    date = models.DateField()
    time = models.TimeField()
    venue = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    registration_deadline = models.DateTimeField()
    # PROTECT: deleting a user must not wipe their events and everyone's registrations.
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='organized_events')
    banner = models.ImageField(upload_to='banners/', blank=True)
    status = models.CharField(max_length=10, choices=Status, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'time']

    def __str__(self):
        return self.title

    @property
    def registration_open(self):
        return self.status == self.Status.PUBLISHED and self.registration_deadline > timezone.now()

    @property
    def starts_at(self):
        return timezone.make_aware(datetime.combine(self.date, self.time))

    def clean(self):
        # Shared by the organizer form and Django Admin.
        errors = {}
        if self.date and self.time and self.registration_deadline:
            if self.registration_deadline > self.starts_at:
                errors['registration_deadline'] = 'Registration must close before the event starts.'
        if self.pk:
            taken = self.registrations.filter(status=Registration.Status.REGISTERED).count()
            if self.capacity is not None and self.capacity < taken:
                errors['capacity'] = f'{taken} students are already registered.'
            # A draft page 404s, so registered students could no longer see or cancel.
            if self.status == self.Status.DRAFT and taken:
                errors['status'] = 'Students are registered: cancel the event instead of making it a draft.'
        if errors:
            raise ValidationError(errors)


class Registration(models.Model):
    class Status(models.TextChoices):
        REGISTERED = 'registered', 'Registered'
        CANCELLED = 'cancelled', 'Cancelled'

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='registrations')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    # default, not auto_now_add: re-registering reuses the cancelled row and resets this.
    registered_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=Status, default=Status.REGISTERED)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['student', 'event'], name='unique_student_event')]

    def __str__(self):
        return f'{self.student} - {self.event}'

    def clean(self):
        # Also covers Django Admin. Callers must be inside a transaction for this to hold.
        if self.status == self.Status.REGISTERED and self.event_id:
            others = Registration.objects.filter(event_id=self.event_id, status=self.Status.REGISTERED)
            if others.exclude(pk=self.pk).count() >= self.event.capacity:
                raise ValidationError('This event is full.')
