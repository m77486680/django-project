from datetime import timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile

from .models import Event, Registration


class HomePageTests(TestCase):
    def test_home_page_loads(self):
        self.assertTemplateUsed(self.client.get(reverse('home')), 'home.html')


class ModelRuleTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('boss', password=None)
        self.client.force_login(self.admin)

    def make_event(self, **changes):
        start = timezone.localtime() + timedelta(days=7)
        fields = dict(
            title='Hackathon', description='d', category='technical', date=start.date(),
            time=start.time(), venue='Lab', capacity=10, organizer=self.admin,
            registration_deadline=start - timedelta(days=1),
        )
        return Event(**{**fields, **changes})

    def test_one_registration_per_student_and_event(self):
        event = self.make_event()
        event.save()
        Registration.objects.create(student=self.admin, event=event)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Registration.objects.create(student=self.admin, event=event)

    def test_validation(self):
        self.make_event().full_clean()
        late = timezone.now() + timedelta(days=30)
        for changes, field in [({'registration_deadline': late}, 'registration_deadline'),
                               ({'capacity': 0}, 'capacity'), ({'date': None}, 'date')]:
            with self.subTest(field), self.assertRaises(ValidationError) as caught:
                self.make_event(**changes).full_clean()
            self.assertIn(field, caught.exception.message_dict)

    def test_admin_adds_event_and_promotes_organizer(self):
        event = self.make_event()
        response = self.client.post(reverse('admin:events_event_add'), {
            'title': event.title, 'description': 'd', 'category': 'technical', 'date': event.date,
            'time': '10:00', 'venue': 'Lab', 'capacity': 5, 'organizer': self.admin.pk, 'status': 'draft',
            'registration_deadline_0': event.date - timedelta(days=1), 'registration_deadline_1': '10:00',
        })
        self.assertRedirects(response, reverse('admin:events_event_changelist'))

        student = User.objects.create_user('asha')
        response = self.client.post(reverse('admin:auth_user_change', args=[student.pk]), {
            'username': 'asha', 'date_joined_0': '2026-01-01', 'date_joined_1': '10:00',
            'profile-TOTAL_FORMS': 1, 'profile-INITIAL_FORMS': 0, 'profile-0-user': student.pk,
            'profile-0-role': 'organizer',
        })
        self.assertRedirects(response, reverse('admin:auth_user_changelist'))
        self.assertEqual(Profile.objects.get(user=student).role, 'organizer')
