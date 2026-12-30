import io
import tempfile
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import Profile

from .models import Event, Registration


def make_user(name, role=Profile.Role.STUDENT):
    user = User.objects.create_user(name)
    Profile.objects.create(user=user, role=role, department='CSE')
    return user


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class EventTestCase(TestCase):
    def setUp(self):
        self.owner = make_user('owner', Profile.Role.ORGANIZER)
        self.other = make_user('other', Profile.Role.ORGANIZER)
        self.start = (timezone.localtime() + timedelta(days=7)).replace(second=0, microsecond=0)
        self.event = self.make_event(self.owner, 'Hackathon')
        self.client.force_login(self.owner)

    def make_event(self, organizer, title, **changes):
        fields = dict(title=title, description='d', category='technical', date=self.start.date(),
                      time=self.start.time(), venue='Lab', capacity=10, organizer=organizer,
                      status='published', registration_deadline=self.start - timedelta(days=1))
        return Event.objects.create(**{**fields, **changes})

    def form_data(self, **changes):
        data = dict(title='New', description='d', category='cultural', date=self.start.strftime('%Y-%m-%d'),
                    time=self.start.strftime('%H:%M'), venue='Hall', capacity=5, status='published',
                    registration_deadline=(self.start - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M'))
        return {**data, **changes}

    def register(self, name, status='registered'):
        return Registration.objects.create(student=make_user(name), event=self.event, status=status)

class OrganizerTests(EventTestCase):
    def test_create_sets_owner_and_saves_banner(self):
        image = io.BytesIO()
        Image.new('RGB', (4, 4)).save(image, 'PNG')
        response = self.client.post(reverse('event_create'), self.form_data(
            organizer=self.other.pk, banner=SimpleUploadedFile('b.png', image.getvalue())))
        self.assertRedirects(response, reverse('organizer_dashboard'))
        event = Event.objects.get(title='New')
        self.assertEqual(event.organizer, self.owner)
        self.assertTrue(event.banner.name.startswith('banners/'))

    def test_only_the_owner_can_touch_an_event(self):
        urls = [reverse(name, args=[self.event.pk]) for name in ['event_edit', 'participants', 'close_registration']]
        for user, status in [(self.other, 404), (make_user('student'), 403), (None, 302)]:
            self.client.logout()
            if user:
                self.client.force_login(user)
            for url in urls:
                with self.subTest(user=user, url=url):
                    method = self.client.post if 'close' in url else self.client.get
                    self.assertEqual(method(url).status_code, status)
            self.assertEqual(self.client.post(urls[0], self.form_data(title='Hijacked')).status_code, status)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, 'Hackathon')
        self.assertTrue(self.event.registration_open)

    def test_dashboard_and_participants_skip_cancelled_and_foreign(self):
        self.make_event(self.other, 'Not mine')
        self.register('asha')
        self.register('gone', 'cancelled')
        response = self.client.get(reverse('organizer_dashboard'))
        self.assertEqual([(e.title, e.registered) for e in response.context['events']], [('Hackathon', 1)])
        response = self.client.get(reverse('participants', args=[self.event.pk]))
        self.assertContains(response, 'asha')
        self.assertNotContains(response, 'gone')

    def test_edit_page_is_prefilled_and_validates(self):
        url = reverse('event_edit', args=[self.event.pk])
        response = self.client.get(url)
        for value in [self.start.strftime('%Y-%m-%d'), self.start.strftime('%H:%M'),
                      (self.start - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')]:
            self.assertContains(response, f'value="{value}"')
        self.register('a')
        self.register('b')
        late = (self.start + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        for changes, message in [({'capacity': 1}, 'already registered'),
                                 ({'registration_deadline': late}, 'before the event starts'),
                                 ({'date': '2020-01-01'}, 'in the past')]:
            with self.subTest(message):
                self.assertContains(self.client.post(url, self.form_data(**changes)), message)

    def test_close_registration(self):
        url = reverse('close_registration', args=[self.event.pk])
        self.assertRedirects(self.client.get(url), reverse('organizer_dashboard'))
        self.event.refresh_from_db()
        self.assertTrue(self.event.registration_open)
        self.client.post(url)
        self.event.refresh_from_db()
        self.assertFalse(self.event.registration_open)
        closed_at = self.event.registration_deadline
        self.client.post(url)
        self.event.refresh_from_db()
        self.assertEqual(self.event.registration_deadline, closed_at)
