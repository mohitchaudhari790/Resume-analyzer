from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import (
    APPEARANCE_THEME_CHOICES,
    AppearancePreference,
    ExtractedSkill,
    Job,
    Profile,
    Resume,
    SavedJob,
)


class DashboardShellTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username='dashboard-ui-user',
            password='test-pass-123',
            first_name='Dashboard',
            is_staff=True,
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_dashboard_renders_refined_header_and_date(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome back, Dashboard')
        self.assertContains(response, 'aria-label="Primary navigation"')
        self.assertContains(response, 'aria-label="Search jobs and skills"')
        self.assertContains(response, 'class="user-avatar" aria-hidden="true">D</span>')
        self.assertContains(response, 'class="welcome-date"')

    def test_sidebar_keeps_all_existing_destinations(self):
        response = self.client.get(reverse('dashboard'))

        existing_destinations = [
            'dashboard',
            'upload_resume',
            'saved_resumes',
            'job_listings',
            'recommended_jobs',
            'ai_job_match',
            'mock_interview_history',
            'aptitude_home',
            'technical_dashboard',
            'technical_voice',
            'technical_compiler',
            'technical_arena',
            'technical_core_cs',
            'technical_assessments',
            'company_preparation_list',
            'technical_performance',
            'saved_jobs',
            'application_tracker',
            'profile_settings',
            'appearance_settings',
            'add_job',
            'logout',
        ]
        for name in existing_destinations:
            with self.subTest(destination=name):
                self.assertContains(response, f'href="{reverse(name)}"')

    def test_global_voice_assistant_renders_across_existing_modules(self):
        pages = [
            'dashboard',
            'upload_resume',
            'job_listings',
            'mock_interview_setup',
            'aptitude_home',
            'technical_dashboard',
            'technical_compiler',
            'technical_arena',
            'appearance_settings',
        ]
        for page in pages:
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="career-ai-voice"')
                self.assertContains(response, 'id="global-voice-toggle"')
                self.assertContains(response, 'value="en">English')
                self.assertContains(response, 'value="hi">Hindi')
                self.assertContains(response, 'value="hinglish">Hinglish')
                self.assertContains(response, 'value="mr">Marathi')
                self.assertContains(response, 'js/global_voice.js')
                self.assertContains(response, 'id="global-voice-pause"')
                self.assertContains(response, 'id="global-voice-replay"')
                self.assertContains(response, 'id="global-voice-mute"')
                self.assertContains(response, 'id="global-voice-orb"')
                self.assertContains(response, 'id="global-voice-waveform"')
                self.assertContains(response, 'data-teacher-configured=')
                self.assertContains(response, 'data-speech-configured=')

    def test_global_voice_destinations_use_existing_django_urls(self):
        response = self.client.get(reverse('dashboard'))
        targets = {
            'data-dashboard-url': 'dashboard',
            'data-resume-url': 'upload_resume',
            'data-technical-url': 'technical_dashboard',
            'data-aptitude-url': 'aptitude_home',
            'data-interview-url': 'mock_interview_setup',
            'data-jobs-url': 'job_listings',
            'data-technical-compiler-url': 'technical_compiler',
            'data-technical-arena-url': 'technical_arena',
            'data-aptitude-history-url': 'aptitude_history',
            'data-interview-history-url': 'mock_interview_history',
            'data-voice-ask-url': 'technical_voice',
            'data-voice-transcribe-url': 'technical_voice_transcribe',
            'data-voice-speak-url': 'technical_voice_speak',
        }
        for attribute, route_name in targets.items():
            with self.subTest(destination=route_name):
                self.assertContains(response, f'{attribute}="{reverse(route_name)}"')

    def test_global_voice_contains_csrf_and_discloses_provider_dependency(self):
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, 'configured speech-to-text provider')
        self.assertContains(response, 'configured AI teacher')
        self.assertContains(response, 'Audio is sent only after consent')
        self.assertIsInstance(response.context['voice_teacher_configured'], bool)
        self.assertIsInstance(response.context['voice_speech_configured'], bool)
        if not response.context['voice_teacher_configured']:
            self.assertContains(response, 'Voice setup needed')
            self.assertContains(response, 'CAREER_AI_TEACHER_API_KEY')

    def test_profile_settings_completion_uses_saved_profile_fields(self):
        user = User.objects.create_user(
            username='profile-progress-user',
            password='test-pass-123',
            first_name='Priya',
            last_name='Patel',
            email='priya@example.com',
        )
        Profile.objects.create(user=user, phone='555-0100', city='Pune')
        self.client.force_login(user)

        response = self.client.get(reverse('profile_settings'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['profile_completion'], 50)
        self.assertContains(response, 'Profile 50 percent complete')
        self.assertNotContains(response, '>80%</span>')

    def test_profile_settings_form_preserves_and_updates_account_identity(self):
        user = User.objects.create_user(username='editable-profile-user', password='test-pass-123')
        self.client.force_login(user)

        response = self.client.post(reverse('profile_settings'), {
            'first_name': 'Asha',
            'last_name': 'Rao',
            'email': 'asha@example.com',
            'phone': '555-0101',
            'city': 'Mumbai',
            'skills': 'Python, Django',
            'education': 'BSc Computer Science',
            'experience': 'Internship',
            'linkedin': 'https://www.linkedin.com/in/asha',
            'portfolio': 'https://asha.example.com',
        })

        self.assertRedirects(response, reverse('profile_settings'))
        user.refresh_from_db()
        self.assertEqual((user.first_name, user.last_name, user.email), ('Asha', 'Rao', 'asha@example.com'))


class JobThemeRenderingTests(TestCase):
    def test_job_pages_render_with_every_saved_theme(self):
        user = User.objects.create_user(username='job-theme-user', password='test-pass-123')
        self.client.force_login(user)
        resume = Resume.objects.create(
            user=user,
            file='resumes/job-theme-test.pdf',
            parsed_text='Python Django SQL',
        )
        ExtractedSkill.objects.create(resume=resume, skill_name='python')
        ExtractedSkill.objects.create(resume=resume, skill_name='django')
        job = Job.objects.create(
            title='Junior Software Engineer',
            company='Example Company',
            location='Pune',
            required_skills='Python, Django, SQL',
            description='Build and maintain web applications.',
            deadline='2030-01-01',
            posted_by=user,
        )
        SavedJob.objects.create(user=user, job=job)
        pages = (
            ('job_listings', ()),
            ('recommended_jobs', ()),
            ('ai_job_match', ()),
            ('saved_jobs', ()),
            ('job_detail', (job.pk,)),
        )

        for theme, _label in APPEARANCE_THEME_CHOICES:
            with self.subTest(theme=theme):
                AppearancePreference.objects.update_or_create(
                    user=user,
                    defaults={
                        'theme': theme,
                        'custom_color': '#7357FF' if theme == 'custom' else '',
                    },
                )
                for page, args in pages:
                    with self.subTest(page=page):
                        response = self.client.get(reverse(page, args=args))
                        self.assertEqual(response.status_code, 200)
                        self.assertContains(response, f'data-theme="{theme}"')
                        self.assertContains(
                            response,
                            'data-custom-color="#7357FF"' if theme == 'custom' else 'data-custom-color=""',
                        )
                        self.assertContains(response, "css/style.css")


class SavedResumeThemeRenderingTests(TestCase):
    def test_uploaded_resume_page_uses_saved_themes_and_existing_resume_data(self):
        user = User.objects.create_user(username='saved-resume-theme-user', password='test-pass-123')
        self.client.force_login(user)
        resume = Resume.objects.create(
            user=user,
            file='resumes/saved-resume-theme-test.pdf',
            parsed_text='Python Django REST APIs SQL',
            ats_score=33,
        )
        ExtractedSkill.objects.create(resume=resume, skill_name='Python')
        ExtractedSkill.objects.create(resume=resume, skill_name='Django')

        for theme, _label in APPEARANCE_THEME_CHOICES:
            with self.subTest(theme=theme):
                AppearancePreference.objects.update_or_create(
                    user=user,
                    defaults={
                        'theme': theme,
                        'custom_color': '#7357FF' if theme == 'custom' else '',
                    },
                )
                response = self.client.get(reverse('saved_resumes'))

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, f'data-theme="{theme}"')
                self.assertContains(response, 'role="progressbar"')
                self.assertContains(response, 'aria-valuenow="33"')
                self.assertContains(response, '33<span>%</span>')
                self.assertContains(response, 'Python')
                self.assertContains(response, '2</strong> Skills')
                self.assertContains(response, '5</strong> Words')
                self.assertContains(response, 'View Analysis')
                self.assertContains(response, 'Download')
                self.assertContains(response, 'deleteResume(')
                self.assertContains(response, 'Upload New Resume')
                self.assertContains(response, 'var(--color-surface-raised)')
                self.assertContains(response, 'var(--gradient-1)')
                self.assertContains(response, 'css/legacy-pages.css')
                self.assertNotContains(response, 'background: white')

                html = response.content.decode()
                card_start = html.index('<article class="resume-card">')
                card_end = html.index('</article>', card_start)
                card_html = html[card_start:card_end]
                self.assertIn('resume-skills', card_html)
                self.assertIn('resume-card-footer', card_html)
