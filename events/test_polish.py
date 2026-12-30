from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import override_settings
from django.urls import reverse

from accounts.models import Profile

from .models import Event, Registration
from .test_organizer import EventTestCase, make_user
from .views import HomeView


class PolishTests(EventTestCase):
    def test_edit_publishes_cancels_and_reopens(self):
        url = reverse('event_edit', args=[self.event.pk])
        Event.objects.filter(pk=self.event.pk).update(banner='banners/keep.png')
        for status in ['draft', 'published', 'cancelled']:
            response = self.client.post(url, self.form_data(title='Renamed', status=status))
            self.assertRedirects(response, reverse('organizer_dashboard'))
            self.event.refresh_from_db()
            self.assertEqual((self.event.title, self.event.status), ('Renamed', status))
            self.assertEqual(self.event.banner.name, 'banners/keep.png')
        self.client.post(url, self.form_data())
        self.client.post(reverse('close_registration', args=[self.event.pk]))
        deadline = (self.start - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')
        self.client.post(url, self.form_data(registration_deadline=deadline))
        self.event.refresh_from_db()
        self.assertTrue(self.event.registration_open)

    def test_promoted_student_can_still_cancel(self):
        student = make_user('asha')
        registration = Registration.objects.create(student=student, event=self.event)
        Profile.objects.filter(user=student).update(role='organizer')
        self.client.force_login(student)
        self.client.post(reverse('cancel_registration', args=[self.event.pk]))
        registration.refresh_from_db()
        self.assertEqual(registration.status, 'cancelled')

    def test_custom_error_pages(self):
        self.assertTemplateUsed(self.client.get('/nope/'), '404.html')
        self.client.raise_request_exception = False
        with mock.patch.object(HomeView, 'get_queryset', side_effect=RuntimeError), self.assertLogs('django.request'):
            response = self.client.get(reverse('home'))
        self.assertContains(response, 'Something went wrong', status_code=500)

    def test_seed_demo(self):
        with self.assertRaises(CommandError):
            call_command('seed_demo')
        with override_settings(DEBUG=True):
            for _ in range(2):
                call_command('seed_demo', stdout=StringIO())
        demo = Event.objects.filter(organizer__username='demo_organizer')
        self.assertEqual(demo.count(), 7)
        self.assertEqual(Registration.objects.count(), 10)
        self.assertTrue(Event.objects.filter(pk=self.event.pk).exists())
        self.assertTrue(self.client.login(username='demo_asha', password='demo-campus-2026'))
