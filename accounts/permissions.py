from django.contrib.auth.mixins import UserPassesTestMixin

from .models import Profile


def is_organizer(user):
    return Profile.objects.filter(user_id=user.pk, role=Profile.Role.ORGANIZER).exists()


# The mixin sends anonymous users to login and gives the wrong role a 403.
class OrganizerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return is_organizer(self.request.user)


class StudentRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_authenticated and not is_organizer(user)
