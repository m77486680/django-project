from django.contrib import admin

from .models import Event, Registration


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'date', 'time', 'venue', 'capacity', 'organizer', 'status']
    list_filter = ['status', 'category', 'date']
    search_fields = ['title', 'venue', 'organizer__username']


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ['student', 'event', 'status', 'registered_at']
    list_filter = ['status', 'event']
    search_fields = ['student__username', 'event__title']
