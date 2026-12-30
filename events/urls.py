from django.urls import path

from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('events/', views.EventListView.as_view(), name='event_list'),
    path('events/<int:pk>/', views.EventDetailView.as_view(), name='event_detail'),
    path('events/<int:pk>/register/', views.RegisterView.as_view(), name='register'),
    path('events/<int:pk>/cancel/', views.CancelRegistrationView.as_view(), name='cancel_registration'),
    path('my-events/', views.MyEventsView.as_view(), name='my_events'),
    path('dashboard/student/', views.StudentDashboardView.as_view(), name='student_dashboard'),
    path('dashboard/organizer/', views.OrganizerDashboardView.as_view(), name='organizer_dashboard'),
    path('events/new/', views.EventCreateView.as_view(), name='event_create'),
    path('events/<int:pk>/edit/', views.EventUpdateView.as_view(), name='event_edit'),
    path('events/<int:pk>/participants/', views.ParticipantListView.as_view(), name='participants'),
    path('events/<int:pk>/close/', views.CloseRegistrationView.as_view(), name='close_registration'),
]
