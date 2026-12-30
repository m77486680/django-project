from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


admin.site.unregister(User)


@admin.register(User)
class UserWithProfileAdmin(UserAdmin):
    inlines = [ProfileInline]
    list_display = [*UserAdmin.list_display, 'role']
    list_filter = [*UserAdmin.list_filter, 'profile__role']
    list_select_related = ['profile']

    @admin.display
    def role(self, user):
        return user.profile.get_role_display() if hasattr(user, 'profile') else '-'
