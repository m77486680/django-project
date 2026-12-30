from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from events.models import Event, Registration

# Known, public password: that is why the command refuses to run with DEBUG off.
DEMO_PASSWORD = 'demo-campus-2026'
ORGANIZER = 'demo_organizer'
STUDENTS = [('demo_asha', 'Asha', 'Rao'), ('demo_ravi', 'Ravi', 'Kumar'), ('demo_meera', 'Meera', 'Iyer')]

# title, category, days from today, capacity, status, days from today registration closes, students registered
EVENTS = [
    ('Hackathon 24h', 'technical', 14, 60, 'published', 12, 2),
    ('Dance Night', 'cultural', 10, 200, 'published', 9, 1),
    ('Robotics Workshop (full)', 'technical', 7, 2, 'published', 6, 2),
    ('Research Seminar (closed)', 'academic', 3, 80, 'published', -1, 1),
    ('Trekking Trip (draft)', 'extracurricular', 30, 25, 'draft', 25, 0),
    ('Quiz Finals (cancelled)', 'academic', 8, 40, 'cancelled', 7, 1),
    ('Freshers Welcome (past)', 'cultural', -20, 300, 'published', -22, 3),
]


class Command(BaseCommand):
    help = ('Create demo accounts and events (DEBUG only). Running it again refreshes the dates and '
            'DELETES everything created under the demo_ accounts.')

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('seed_demo uses a public password, so it only runs with DEBUG on.')
        organizer = self.user(ORGANIZER, 'Demo', 'Organizer', Profile.Role.ORGANIZER)
        students = [self.user(*student, Profile.Role.STUDENT) for student in STUDENTS]
        Registration.objects.filter(student__in=students).delete()
        Event.objects.filter(organizer=organizer).delete()

        now = timezone.localtime().replace(second=0, microsecond=0)
        for title, category, days, capacity, status, closes, count in EVENTS:
            start = (now + timedelta(days=days)).replace(hour=10, minute=0)
            event = Event(title=title, category=category, description=f'Demo event: {title}.',
                          date=start.date(), time=start.time(), venue='Main Auditorium', capacity=capacity,
                          organizer=organizer, status=status,
                          registration_deadline=min(now + timedelta(days=closes), start))
            event.full_clean()
            event.save()
            for student in students[:count]:
                registration = Registration(student=student, event=event)
                registration.full_clean()
                registration.save()
        self.stdout.write(self.style.SUCCESS(f'Demo data ready. Log in as {ORGANIZER} or demo_asha; see README.md.'))

    def user(self, username, first_name, last_name, role):
        user, _ = User.objects.get_or_create(username=username)
        user.first_name, user.last_name = first_name, last_name
        user.email = f'{username}@example.com'
        user.set_password(DEMO_PASSWORD)
        user.save()
        Profile.objects.update_or_create(user=user, defaults={'role': role, 'department': 'Computer Science'})
        return user
