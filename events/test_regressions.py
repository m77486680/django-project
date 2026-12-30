import threading
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TransactionTestCase
from django.urls import reverse

from accounts.forms import SignupForm
from accounts.models import Profile

from .models import Event, Registration
from .test_organizer import EventTestCase, make_user


class SignupLoadTests(TransactionTestCase):
    def test_many_signups_at_once(self):
        barrier, errors = threading.Barrier(25), []

        def signup(i):
            try:
                form = SignupForm({'username': f'u{i}', 'first_name': 'a', 'last_name': 'b', 'email': 'a@b.co',
                                   'department': 'CSE', 'password1': 'violet-harbor-92', 'password2': 'violet-harbor-92'})
                barrier.wait()
                assert form.is_valid(), form.errors
                form.save()
            except Exception as error:
                errors.append(repr(error))
            finally:
                connection.close()

        threads = [threading.Thread(target=signup, args=[i]) for i in range(25)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        self.assertEqual(Profile.objects.count(), 25)


class BugTests(EventTestCase):
    def test_draft_with_registrations_is_rejected(self):
        self.register('a')
        response = self.client.post(reverse('event_edit', args=[self.event.pk]), self.form_data(status='draft'))
        self.assertContains(response, 'cancel the event instead')

    def test_admin_cannot_lower_capacity_below_registered(self):
        self.register('a')
        self.register('b')
        self.client.force_login(User.objects.create_superuser('boss'))
        response = self.client.post(reverse('admin:events_event_change', args=[self.event.pk]), {
            'title': 't', 'description': 'd', 'category': 'technical', 'date': self.start.date(),
            'time': self.start.strftime('%H:%M'), 'venue': 'v', 'capacity': 1, 'organizer': self.owner.pk,
            'status': 'published', 'registration_deadline_0': self.start.date(), 'registration_deadline_1': '00:00'})
        self.assertContains(response, 'already registered')

    def test_get_on_post_only_urls_redirects(self):
        for name in ['cancel_registration', 'close_registration']:
            with self.subTest(name):
                self.assertEqual(self.client.get(reverse(name, args=[self.event.pk])).status_code, 302)

    def test_cancel_twice(self):
        student = make_user('asha')
        Registration.objects.create(student=student, event=self.event)
        self.client.force_login(student)
        url = reverse('cancel_registration', args=[self.event.pk])
        self.client.post(url)
        self.assertEqual(self.client.post(url).status_code, 302)

    def test_probes(self):
        self.client.raise_request_exception = False
        huge = 10 ** 20
        self.assertEqual(self.client.get(f'/events/{huge}/').status_code, 404)
        url = reverse('event_create')
        for changes in [{'capacity': huge}, {'banner': SimpleUploadedFile('x.png', b'not an image')},
                        {'date': '9999-12-31', 'time': '23:59'}, {'title': '\x00'}]:
            with self.subTest(list(changes)):
                self.assertLess(self.client.post(url, self.form_data(**changes)).status_code, 500)
        self.assertLess(self.client.get(reverse('event_list'), {'q': '\x00' + 'x' * 5000}).status_code, 500)
        Registration.objects.create(student=User.objects.create_user('noprofile'), event=self.event)
        self.assertContains(self.client.get(reverse('participants', args=[self.event.pk])), 'noprofile')

    def test_past_event_with_seconds_stays_editable(self):
        # Django Admin's "Now" link stores seconds, which the time input drops.
        past = self.start - timedelta(days=30)
        Event.objects.filter(pk=self.event.pk).update(
            date=past.date(), time=past.time().replace(second=33), registration_deadline=past - timedelta(days=1))
        response = self.client.post(reverse('event_edit', args=[self.event.pk]), self.form_data(
            date=past.strftime('%Y-%m-%d'), time=past.strftime('%H:%M'),
            registration_deadline=(past - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')))
        self.assertRedirects(response, reverse('organizer_dashboard'))
