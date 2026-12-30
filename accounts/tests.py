from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Profile

SIGNUP = {
    'username': 'asha', 'first_name': 'Asha', 'last_name': 'Rao', 'email': 'asha@example.com',
    'department': 'CSE', 'password1': 'violet-harbor-92', 'password2': 'violet-harbor-92',
}


class AuthTests(TestCase):
    def make_user(self, name, role=None):
        user = User.objects.create_user(name)
        if role:
            Profile.objects.create(user=user, role=role)
        return user

    def test_signup_is_always_student_and_logs_in(self):
        response = self.client.post(reverse('signup'), {**SIGNUP, 'role': 'organizer'})
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        user = User.objects.get(username='asha')
        self.assertEqual(user.profile.role, Profile.Role.STUDENT)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_duplicate_username_creates_nothing(self):
        self.make_user('asha')
        response = self.client.post(reverse('signup'), SIGNUP)
        self.assertContains(response, 'already exists')
        self.assertEqual((User.objects.count(), Profile.objects.count()), (1, 0))

    def test_login_and_logout(self):
        User.objects.create_user('asha', password=SIGNUP['password1'])
        response = self.client.post(reverse('login'), {'username': 'asha', 'password': SIGNUP['password1']})
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_each_role_reaches_only_its_dashboard(self):
        student, organizer = reverse('student_dashboard'), reverse('organizer_dashboard')
        for name, role, own, other in [('s', 'student', student, organizer),
                                       ('o', 'organizer', organizer, student),
                                       ('noprofile', None, student, organizer)]:
            with self.subTest(name):
                self.client.force_login(self.make_user(name, role))
                self.assertRedirects(self.client.get(reverse('dashboard')), own)
                self.assertContains(self.client.get(other), "have access", status_code=403)

    def test_anonymous_is_sent_to_login(self):
        for name in ['dashboard', 'student_dashboard', 'organizer_dashboard']:
            url = reverse(name)
            self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
