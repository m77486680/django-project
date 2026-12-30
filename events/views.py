from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, UpdateView, View

from accounts.permissions import OrganizerRequiredMixin, StudentRequiredMixin, is_organizer

from .forms import EventForm
from .models import Event, Registration
from .services import register_student


class HomeView(ListView):
    template_name = 'home.html'
    context_object_name = 'events'

    def get_queryset(self):
        return Event.objects.upcoming().with_seats()[:6]


class EventListView(ListView):
    # shortcut: no pagination, add it when upcoming events run into the dozens.
    template_name = 'events/event_list.html'
    context_object_name = 'events'

    def get_queryset(self):
        events = Event.objects.upcoming().with_seats()
        query = self.request.GET.get('q', '').strip()
        category = self.request.GET.get('category', '')
        if query:
            events = events.filter(Q(title__icontains=query) | Q(description__icontains=query)
                                   | Q(venue__icontains=query))
        if category in Event.Category.values:
            events = events.filter(category=category)
        return events

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            q=self.request.GET.get('q', '').strip(), category=self.request.GET.get('category', ''),
            categories=Event.Category.choices, **kwargs)


class EventDetailView(DetailView):
    template_name = 'events/event_detail.html'

    def get_queryset(self):
        # Past events stay reachable; drafts and cancelled ones 404.
        return Event.objects.published().with_seats().select_related('organizer')

    def get_context_data(self, **kwargs):
        user, event = self.request.user, self.object
        registration = None
        if user.is_authenticated:
            registration = event.registrations.filter(student=user, status=Registration.Status.REGISTERED).first()
        return super().get_context_data(
            registration=registration, organizer_viewing=is_organizer(user),
            can_cancel=registration is not None and event.starts_at > timezone.now(), **kwargs)


class RegisterView(StudentRequiredMixin, View):
    def get(self, request, pk):
        # Where login's ?next= lands after a session expired mid-click.
        return redirect('event_detail', pk=pk)

    def post(self, request, pk):
        try:
            register_student(request.user, pk)
        except ValidationError as error:
            messages.error(request, ' '.join(error.messages))
        else:
            messages.success(request, 'You are registered.')
        return redirect('event_detail', pk=pk)


class CancelRegistrationView(LoginRequiredMixin, View):
    # Not student-only: someone promoted to organizer must still be able to cancel.
    def get(self, request, pk):
        return redirect('dashboard')

    def post(self, request, pk):
        registration = (Registration.objects.select_related('event')
                        .filter(event_id=pk, student=request.user, status=Registration.Status.REGISTERED).first())
        if registration is None:  # double click or a stale tab
            messages.info(request, 'You have no active registration for that event.')
        elif registration.event.starts_at <= timezone.now():
            messages.error(request, 'The event has started, so it can no longer be cancelled.')
        else:
            registration.status = Registration.Status.CANCELLED
            registration.save(update_fields=['status'])
            messages.success(request, f'Registration for "{registration.event.title}" cancelled.')
        return redirect('dashboard')


class MyEventsView(StudentRequiredMixin, ListView):
    template_name = 'events/my_events.html'
    context_object_name = 'registrations'

    def get_queryset(self):
        return (Registration.objects.filter(student=self.request.user)
                .select_related('event').order_by('-registered_at'))


class StudentDashboardView(MyEventsView):
    template_name = 'events/student_dashboard.html'

    def get_queryset(self):
        return (super().get_queryset()
                .filter(status=Registration.Status.REGISTERED, event__date__gte=timezone.localdate())
                .exclude(event__status=Event.Status.CANCELLED)
                .order_by('event__date', 'event__time'))


class OwnEventsMixin(OrganizerRequiredMixin):
    # Someone else's event is not in the queryset, so it 404s.
    def get_queryset(self):
        return Event.objects.filter(organizer=self.request.user)


class OrganizerDashboardView(OwnEventsMixin, ListView):
    template_name = 'events/organizer_dashboard.html'
    context_object_name = 'events'

    def get_queryset(self):
        return super().get_queryset().with_seats()


class EventFormMixin(SuccessMessageMixin):
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    success_url = reverse_lazy('organizer_dashboard')
    success_message = 'Saved "%(title)s".'


class EventCreateView(OrganizerRequiredMixin, EventFormMixin, CreateView):
    def form_valid(self, form):
        form.instance.organizer = self.request.user
        return super().form_valid(form)


class EventUpdateView(OwnEventsMixin, EventFormMixin, UpdateView):
    pass


class ParticipantListView(OwnEventsMixin, DetailView):
    template_name = 'events/participants.html'

    def get_context_data(self, **kwargs):
        participants = (self.object.registrations.filter(status=Registration.Status.REGISTERED)
                        .select_related('student__profile').order_by('registered_at'))
        return super().get_context_data(participants=participants, **kwargs)


class CloseRegistrationView(OwnEventsMixin, View):
    def get(self, request, pk):
        return redirect('organizer_dashboard')

    def post(self, request, pk):
        event = get_object_or_404(self.get_queryset(), pk=pk)
        now = timezone.now()
        # Never move a past deadline forward: it could end up after the event start.
        if self.get_queryset().filter(pk=pk, registration_deadline__gt=now).update(registration_deadline=now):
            messages.success(request, f'Registration closed for "{event.title}".')
        return redirect('organizer_dashboard')
