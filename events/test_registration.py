import threading
import time
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import connection
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Event, Registration
from .services import register_student
from .test_organizer import EventTestCase, make_user


class RegistrationTests(EventTestCase):
    def setUp(self):
        super().setUp()
        self.student = make_user('asha')
        self.client.force_login(self.student)

    def post(self, name, event=None):
        return self.client.post(reverse(name, args=[(event or self.event).pk]), follow=True)

    def active(self):
        return Registration.objects.filter(status='registered').count()

    def test_register_duplicate_cancel_and_register_again(self):
        self.assertContains(self.post('register'), 'You are registered.')
        self.event.capacity = 1
        self.event.save()
        # Duplicate is reported even though the event is now full.
        self.assertContains(self.post('register'), 'already registered')
        self.post('cancel_registration')
        self.assertEqual(self.active(), 0)
        self.post('register')
        self.assertEqual((Registration.objects.count(), self.active()), (1, 1))

    def test_full_late_and_hidden_events_are_rejected(self):
        self.post('register')
        self.post('cancel_registration')
        self.event.capacity = 1
        self.event.save()
        self.register('ravi')
        self.assertContains(self.post('register'), 'This event is full.')
        late = self.make_event(self.owner, 'Late', registration_deadline=timezone.now())
        self.assertContains(self.post('register', late), 'is closed')
        for status in ['draft', 'cancelled']:
            hidden = self.make_event(self.owner, status, status=status)
            self.assertEqual(self.post('register', hidden).status_code, 404)
        self.assertEqual(self.active(), 1)

    def test_who_may_register_and_cancel(self):
        theirs = self.register('ravi')
        self.assertContains(self.post('cancel_registration'), 'no active registration')
        theirs.refresh_from_db()
        self.assertEqual(theirs.status, 'registered')

        self.post('register')
        yesterday = timezone.localdate() - timedelta(days=1)
        Event.objects.filter(pk=self.event.pk).update(date=yesterday)
        self.assertContains(self.post('cancel_registration'), 'has started')
        self.assertEqual(self.active(), 2)

        url = reverse('register', args=[self.event.pk])
        self.assertRedirects(self.client.get(url), reverse('event_detail', args=[self.event.pk]))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.post(url), f"{reverse('login')}?next={url}")

    def test_cancelled_event_is_not_linked_or_upcoming(self):
        self.post('register')
        link = reverse('event_detail', args=[self.event.pk])
        self.assertContains(self.client.get(reverse('my_events')), link)
        self.event.status = 'cancelled'
        self.event.save()
        history = self.client.get(reverse('my_events'))
        self.assertContains(history, 'Event cancelled')
        self.assertNotContains(history, link)
        self.assertEqual(list(self.client.get(reverse('student_dashboard')).context['registrations']), [])

    def test_admin_cannot_overfill(self):
        self.event.capacity = 1
        self.event.save()
        self.register('ravi')
        self.client.force_login(User.objects.create_superuser('boss'))
        response = self.client.post(reverse('admin:events_registration_add'), {
            'student': self.student.pk, 'event': self.event.pk, 'status': 'registered',
            'registered_at_0': '2026-01-01', 'registered_at_1': '10:00'})
        self.assertContains(response, 'This event is full.')
        self.assertEqual(self.active(), 1)


class LastSeatRaceTests(TransactionTestCase):
    def test_only_one_student_gets_the_last_seat(self):
        start = timezone.localtime() + timedelta(days=7)
        event = Event.objects.create(
            title='t', description='d', category='technical', date=start.date(), time=start.time(),
            venue='v', capacity=1, organizer=User.objects.create_user('o'), status='published',
            registration_deadline=start - timedelta(days=1))
        students = [User.objects.create_user(f's{i}') for i in range(5)]
        barrier, results = threading.Barrier(len(students)), []
        check = Registration.full_clean

        def slow_check(registration):
            check(registration)
            time.sleep(0.1)  # widen the gap between the capacity check and the save

        def attempt(student):
            try:
                barrier.wait()
                register_student(student, event.pk)
                results.append('ok')
            except ValidationError as error:
                results.append(error.messages[0])
            except Exception as error:
                results.append(repr(error))
            finally:
                connection.close()

        with mock.patch.object(Registration, 'full_clean', slow_check):
            threads = [threading.Thread(target=attempt, args=[s]) for s in students]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        self.assertEqual(sorted(results), ['This event is full.'] * 4 + ['ok'])
        self.assertEqual(Registration.objects.count(), 1)
