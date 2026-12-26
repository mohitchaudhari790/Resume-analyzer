import re

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import AppearancePreference, DEFAULT_APPEARANCE_THEME


class AppearanceSettingsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='appearance-user', password='test-pass-123')
        cls.other_user = User.objects.create_user(username='appearance-other', password='test-pass-123')

    def setUp(self):
        self.client.force_login(self.user)
        self.url = reverse('appearance_settings')

    def test_settings_page_shows_themes_and_csrf_form(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Emerald Luxury')
        self.assertContains(response, 'Pure Light')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, 'Apply and save')

    def test_saves_a_preset_for_the_authenticated_user(self):
        response = self.client.post(self.url, {
            'action': 'save',
            'theme': 'arctic-teal',
            'custom_color': '',
        })

        self.assertRedirects(response, self.url)
        preference = AppearancePreference.objects.get(user=self.user)
        self.assertEqual(preference.theme, 'arctic-teal')
        self.assertEqual(preference.custom_color, '')
        self.assertFalse(AppearancePreference.objects.filter(user=self.other_user).exists())

    def test_saves_valid_custom_hex_and_rejects_invalid_hex(self):
        valid_response = self.client.post(self.url, {
            'action': 'save',
            'theme': 'custom',
            'custom_color': '#12aBcF',
        })
        self.assertRedirects(valid_response, self.url)
        self.assertEqual(
            AppearancePreference.objects.get(user=self.user).custom_color,
            '#12aBcF',
        )

        invalid_response = self.client.post(self.url, {
            'action': 'save',
            'theme': 'custom',
            'custom_color': 'red',
        })
        self.assertEqual(invalid_response.status_code, 200)
        self.assertContains(invalid_response, 'six-digit HEX color')
        self.assertEqual(
            AppearancePreference.objects.get(user=self.user).custom_color,
            '#12aBcF',
        )

    def test_custom_theme_requires_color(self):
        response = self.client.post(self.url, {
            'action': 'save',
            'theme': 'custom',
            'custom_color': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose a custom accent color.')
        self.assertFalse(AppearancePreference.objects.filter(user=self.user).exists())

    def test_reset_deletes_only_current_users_preference(self):
        preference = AppearancePreference.objects.create(
            user=self.user,
            theme='pure-light',
        )
        other_preference = AppearancePreference.objects.create(
            user=self.other_user,
            theme='champagne-gold',
        )

        response = self.client.post(self.url, {'action': 'reset'})

        self.assertRedirects(response, self.url)
        self.assertFalse(AppearancePreference.objects.filter(pk=preference.pk).exists())
        self.assertTrue(AppearancePreference.objects.filter(pk=other_preference.pk).exists())

    def test_invalid_action_does_not_change_saved_preference(self):
        preference = AppearancePreference.objects.create(user=self.user, theme='pure-light')

        response = self.client.post(self.url, {'action': 'delete-all'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose a valid appearance action.')
        preference.refresh_from_db()
        self.assertEqual(preference.theme, 'pure-light')

    def test_view_requires_authentication(self):
        self.client.logout()

        response = self.client.get(self.url)

        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')

    def test_csrf_protection_remains_enabled(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)

        response = csrf_client.post(self.url, {
            'action': 'save',
            'theme': 'pure-light',
            'custom_color': '',
        })
        self.assertEqual(response.status_code, 403)

        form_response = csrf_client.get(self.url)
        match = re.search(rb'name="csrfmiddlewaretoken" value="([^"]+)"', form_response.content)
        self.assertIsNotNone(match)
        accepted_response = csrf_client.post(self.url, {
            'csrfmiddlewaretoken': match.group(1).decode(),
            'action': 'save',
            'theme': 'pure-light',
            'custom_color': '',
        })
        self.assertRedirects(accepted_response, self.url)
        self.assertEqual(
            AppearancePreference.objects.get(user=self.user).theme,
            'pure-light',
        )

    def test_missing_preference_uses_default_theme(self):
        response = self.client.get(self.url)

        self.assertEqual(response.context['saved_theme'], DEFAULT_APPEARANCE_THEME)
