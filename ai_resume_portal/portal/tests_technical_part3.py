from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    CompanyPreparation,
    CompanyPreparationProgress,
    CoreQuestion,
    CoreSubject,
    CoreTopic,
    CoreTopicProgress,
    TechnicalAssessmentAttempt,
    TechnicalAssessmentQuestion,
)
from .technical_assessment_services import create_attempt, finish_attempt, question_bank


class TechnicalPreparationPart3Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='part3_student', password='test-password')
        cls.other_user = User.objects.create_user(username='part3_other', password='test-password')
        cls.subject = CoreSubject.objects.get(slug='dbms')
        cls.topic = CoreTopic.objects.get(slug='dbms-relational-sql')
        cls.company = CompanyPreparation.objects.get(slug='infosys')

    def setUp(self):
        self.client.force_login(self.user)

    def test_seeded_subject_banks_offer_all_test_sizes(self):
        for subject in CoreSubject.objects.filter(is_active=True):
            self.assertGreaterEqual(
                question_bank('subject', subject).count(),
                30,
                subject.slug,
            )
        for question in CoreQuestion.objects.filter(is_active=True):
            with self.subTest(question=question.pk):
                self.assertIsInstance(question.options, list)
                self.assertEqual(len(question.options), 4)
                self.assertEqual(len(set(question.options)), 4)
                self.assertIn(question.correct_option, range(4))

    def test_core_subject_topic_and_company_pages_render(self):
        urls = [
            reverse('technical_core_cs'),
            reverse('technical_subject', args=[self.subject.slug]),
            reverse('technical_topic', args=[self.topic.slug]),
            reverse('company_preparation_list'),
            reverse('company_preparation_detail', args=[self.company.slug]),
            reverse('technical_assessments'),
            reverse('technical_performance'),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)

    def test_assessment_setup_and_question_pages_render(self):
        setup = self.client.get(
            reverse('technical_assessment_start', args=['subject', self.subject.slug]),
        )
        self.assertEqual(setup.status_code, 200)
        self.assertContains(setup, '30 questions')
        attempt = create_attempt(
            self.user,
            'subject',
            self.subject,
            question_count=10,
            difficulty='all',
            timed=True,
            duration_minutes=10,
        )
        question_response = self.client.get(
            reverse('technical_assessment_question', args=[attempt.pk, 1]),
        )
        self.assertEqual(question_response.status_code, 200)
        self.assertContains(question_response, 'ASSESSMENT')
        self.assertEqual(len(question_response.context['answer'].options), 4)

    def test_topic_completion_is_saved_for_signed_in_student(self):
        response = self.client.post(
            reverse('technical_topic', args=[self.topic.slug]),
            {'action': 'complete'},
        )
        self.assertRedirects(response, reverse('technical_topic', args=[self.topic.slug]))
        self.assertTrue(CoreTopicProgress.objects.get(user=self.user, topic=self.topic).completed)
        self.assertFalse(CoreTopicProgress.objects.filter(user=self.other_user).exists())

    def test_topic_practice_checks_answer_without_creating_fake_score(self):
        question = CoreQuestion.objects.filter(topic=self.topic, company__isnull=True).first()
        response = self.client.post(
            reverse('technical_topic', args=[self.topic.slug]),
            {
                'action': 'practice',
                'question_id': question.pk,
                'answer': question.correct_option,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Correct.')
        self.assertContains(response, question.options[question.correct_option])
        self.assertFalse(TechnicalAssessmentAttempt.objects.exists())

    def test_company_progress_only_tracks_selected_account_and_valid_sections(self):
        response = self.client.post(
            reverse('company_preparation_detail', args=[self.company.slug]),
            {'action': 'progress', 'section_slug': 'aptitude', 'completed': 'on'},
        )
        self.assertRedirects(response, reverse('company_preparation_detail', args=[self.company.slug]))
        self.assertTrue(CompanyPreparationProgress.objects.filter(
            user=self.user,
            company=self.company,
            section_slug='aptitude',
            completed=True,
        ).exists())
        self.assertFalse(CompanyPreparationProgress.objects.filter(user=self.other_user).exists())

    def test_company_progress_rejects_unknown_roadmap_section(self):
        response = self.client.post(
            reverse('company_preparation_detail', args=[self.company.slug]),
            {'action': 'progress', 'section_slug': 'not-a-real-section', 'completed': 'on'},
        )
        self.assertEqual(response.status_code, 404)

    def test_assessment_setup_creates_private_randomized_snapshot(self):
        ordered_questions = list(question_bank('subject', self.subject)[:10])
        with patch(
            'portal.technical_assessment_services.random.sample',
            side_effect=lambda values, count: list(values)[:count],
        ), patch(
            'portal.technical_assessment_services.random.shuffle',
            side_effect=lambda values: values.reverse(),
        ):
            response = self.client.post(
                reverse('technical_assessment_start', args=['subject', self.subject.slug]),
                {'question_count': '10', 'difficulty': 'all', 'timed': ''},
            )
        self.assertEqual(response.status_code, 302)
        attempt = TechnicalAssessmentAttempt.objects.get(user=self.user)
        self.assertEqual(attempt.status, 'in_progress')
        self.assertFalse(attempt.timed)
        self.assertIsNone(attempt.duration_seconds)
        snapshots = list(attempt.questions.all())
        self.assertEqual(len(snapshots), 10)
        self.assertEqual(
            [item.question_id for item in snapshots],
            [question.pk for question in ordered_questions],
        )
        for snapshot in snapshots:
            self.assertEqual(snapshot.options[snapshot.correct_option], snapshot.question.options[snapshot.question.correct_option])
            self.assertEqual(len(set(snapshot.options)), 4)

    def test_assessment_setup_rejects_invalid_size_and_insufficient_topic_size(self):
        response = self.client.post(
            reverse('technical_assessment_start', args=['subject', self.subject.slug]),
            {'question_count': '31', 'difficulty': 'all', 'timed': ''},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TechnicalAssessmentAttempt.objects.exists())

        response = self.client.post(
            reverse('technical_assessment_start', args=['topic', self.topic.slug]),
            {'question_count': '20', 'difficulty': 'all', 'timed': ''},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TechnicalAssessmentAttempt.objects.exists())

    def test_answer_submission_scoring_and_completed_answer_immutability(self):
        attempt = create_attempt(
            self.user,
            'topic',
            self.topic,
            question_count=10,
            difficulty='all',
            timed=False,
            duration_minutes=None,
        )
        first_answer = attempt.questions.get(order=1)
        second_answer = attempt.questions.get(order=2)
        response = self.client.post(
            reverse('technical_assessment_question', args=[attempt.pk, 1]),
            {
                'action': 'finish',
                'selected_option': str(first_answer.correct_option),
            },
        )
        self.assertRedirects(response, reverse('technical_assessment_result', args=[attempt.pk]))
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, 'submitted')
        self.assertEqual(attempt.correct_count, 1)
        self.assertEqual(attempt.score_percent, 10)
        self.assertTrue(attempt.questions.get(pk=first_answer.pk).was_correct)
        self.assertFalse(attempt.questions.get(pk=second_answer.pk).was_correct)
        first_answer.refresh_from_db()
        first_answer.selected_option = (first_answer.correct_option + 1) % 4
        with self.assertRaises(ValidationError):
            first_answer.save()

    def test_assessment_result_and_navigation_preserve_selected_answers(self):
        attempt = create_attempt(
            self.user,
            'subject',
            self.subject,
            question_count=10,
            difficulty='all',
            timed=False,
            duration_minutes=None,
        )
        first_answer = attempt.questions.get(order=1)
        second_answer = attempt.questions.get(order=2)
        response = self.client.post(
            reverse('technical_assessment_question', args=[attempt.pk, 1]),
            {
                'action': f'jump:{second_answer.order}',
                'selected_option': str(first_answer.correct_option),
            },
        )
        self.assertEqual(
            response.status_code,
            302,
            response.context.get('error') if response.context else response.content.decode(),
        )
        self.assertRedirects(response, reverse(
            'technical_assessment_question',
            args=[attempt.pk, second_answer.order],
        ))
        first_answer.refresh_from_db()
        self.assertEqual(first_answer.selected_option, first_answer.correct_option)
        finish_attempt(attempt)
        response = self.client.get(reverse('technical_assessment_result', args=[attempt.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Correct answers and explanations')

    def test_invalid_answer_and_invalid_navigation_are_rejected_without_saving(self):
        attempt = create_attempt(
            self.user,
            'topic',
            self.topic,
            question_count=10,
            difficulty='all',
            timed=False,
            duration_minutes=None,
        )
        answer = attempt.questions.get(order=1)
        response = self.client.post(
            reverse('technical_assessment_question', args=[attempt.pk, 1]),
            {'action': 'jump:99', 'selected_option': '0'},
        )
        self.assertEqual(response.status_code, 200)
        answer.refresh_from_db()
        self.assertIsNone(answer.selected_option)

        response = self.client.post(
            reverse('technical_assessment_question', args=[attempt.pk, 1]),
            {'action': 'save', 'selected_option': '4'},
        )
        self.assertEqual(response.status_code, 200)
        answer.refresh_from_db()
        self.assertIsNone(answer.selected_option)

    def test_expired_timed_assessment_is_finished_server_side(self):
        attempt = create_attempt(
            self.user,
            'topic',
            self.topic,
            question_count=10,
            difficulty='all',
            timed=True,
            duration_minutes=10,
        )
        attempt.expires_at = timezone.now() - timedelta(seconds=1)
        attempt.save(update_fields=['expires_at'])
        response = self.client.get(
            reverse('technical_assessment_question', args=[attempt.pk, 1]),
        )
        self.assertRedirects(response, reverse('technical_assessment_result', args=[attempt.pk]))
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, 'expired')
        self.assertIsNotNone(attempt.completed_at)

    def test_another_student_cannot_read_or_submit_assessment(self):
        attempt = create_attempt(
            self.user,
            'topic',
            self.topic,
            question_count=10,
            difficulty='all',
            timed=False,
            duration_minutes=None,
        )
        first_question_url = reverse('technical_assessment_question', args=[attempt.pk, 1])
        result_url = reverse('technical_assessment_result', args=[attempt.pk])
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(first_question_url).status_code, 404)
        self.assertEqual(self.client.post(first_question_url, {'action': 'finish'}).status_code, 404)
        self.assertEqual(self.client.get(result_url).status_code, 404)
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, 'in_progress')

    def test_assessment_and_performance_pages_are_login_required(self):
        self.client.logout()
        protected_urls = [
            reverse('technical_core_cs'),
            reverse('technical_assessments'),
            reverse('technical_performance'),
        ]
        for url in protected_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)

    def test_part3_post_forms_keep_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        url = reverse('technical_topic', args=[self.topic.slug])
        response = client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('csrftoken', client.cookies)
        blocked = client.post(url, {'action': 'complete'})
        self.assertEqual(blocked.status_code, 403)
        token = client.cookies['csrftoken'].value
        allowed = client.post(
            url,
            {'action': 'complete'},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(allowed.status_code, 302)

    def test_completed_attempts_and_performance_are_owner_scoped(self):
        attempt = create_attempt(
            self.user,
            'subject',
            self.subject,
            question_count=10,
            difficulty='all',
            timed=False,
            duration_minutes=None,
        )
        finish_attempt(attempt)
        response = self.client.get(reverse('technical_assessments'))
        self.assertContains(response, self.subject.title)
        self.client.force_login(self.other_user)
        response = self.client.get(reverse('technical_assessments'))
        self.assertContains(response, 'No completed technical assessments yet')
        self.assertNotContains(response, f'{attempt.score_percent}% · {attempt.correct_count}/{attempt.question_count}')

    def test_duplicate_progress_constraints_prevent_duplicate_rows(self):
        CoreTopicProgress.objects.create(user=self.user, topic=self.topic, completed=True)
        with self.assertRaises(IntegrityError):
            CoreTopicProgress.objects.create(user=self.user, topic=self.topic, completed=True)


class CoreQuestionValidationTests(TestCase):
    def test_question_requires_four_distinct_nonempty_options(self):
        topic = CoreTopic.objects.get(slug='dbms-relational-sql')
        question = CoreQuestion(
            topic=topic,
            prompt='Example validation question?',
            options=['one', 'one', '', 'four'],
            correct_option=0,
            explanation='Example.',
        )
        with self.assertRaises(ValidationError):
            question.clean()
