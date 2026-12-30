from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from .test_organizer import EventTestCase


class PublicTests(EventTestCase):
    def titles(self, name, **params):
        return [e.title for e in self.client.get(reverse(name), params).context['events']]

    def test_drafts_cancelled_and_past_events(self):
        past = self.make_event(self.owner, 'Past', date=timezone.localdate() - timedelta(days=1))
        hidden = [self.make_event(self.owner, s, status=s) for s in ['draft', 'cancelled']]
        for name in ['home', 'event_list']:
            self.assertEqual(self.titles(name), ['Hackathon'])
        for event, status in [(hidden[0], 404), (hidden[1], 404), (past, 200)]:
            with self.subTest(event.title):
                self.assertEqual(self.client.get(reverse('event_detail', args=[event.pk])).status_code, status)

    def test_search_and_category(self):
        self.make_event(self.owner, 'Dance night', category='cultural', venue='Auditorium')
        for params, expected in [({'q': ' hack '}, ['Hackathon']),
                                 ({'q': 'auditorium'}, ['Dance night']),
                                 ({'category': 'cultural'}, ['Dance night']),
                                 ({'q': 'hack', 'category': 'cultural'}, []),
                                 ({'category': 'junk'}, ['Dance night', 'Hackathon'])]:
            with self.subTest(params):
                self.assertCountEqual(self.titles('event_list', **params), expected)

    def test_seats_left_and_full(self):
        url = reverse('event_detail', args=[self.event.pk])
        self.event.capacity = 2
        self.event.save()
        self.register('a')
        self.register('gone', 'cancelled')
        self.assertEqual(self.client.get(url).context['event'].seats_left, 1)
        self.register('b')
        self.assertContains(self.client.get(url), 'Full')
        self.assertContains(self.client.get(reverse('event_list')), 'Full')
