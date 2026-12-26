from datetime import timedelta
import re

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .aptitude_views import retrieve_questions
from .models import AptitudeAttempt, AptitudeAttemptQuestion, AptitudeQuestion


class AptitudeModuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='aptitude-user', password='test-pass-123')
        cls.other_user = User.objects.create_user(username='other-user', password='test-pass-123')

    def setUp(self):
        self.client.force_login(self.user)

    @staticmethod
    def _csrf_token(response):
        match = re.search(rb'name="csrfmiddlewaretoken" value="([^"]+)"', response.content)
        if not match:
            raise AssertionError('The rendered form did not contain a CSRF token.')
        return match.group(1).decode()

    def start_test(self, duration='20', count=20):
        response = self.client.post(reverse('aptitude_start'), {
            'mode': AptitudeAttempt.MODE_TEST,
            'duration_minutes': duration,
            'question_count': str(count),
        })
        self.assertEqual(response.status_code, 302)
        attempt = AptitudeAttempt.objects.filter(user=self.user).latest('started_at')
        return attempt

    def test_curated_bank_and_topic_retrieval(self):
        required_topics = {
            'quantitative': {
                'Percentages', 'Profit and Loss', 'Discount', 'Ratio and Proportion',
                'Time and Work', 'Speed and distance', 'Simple interest',
                'Compound Interest', 'Average', 'Number System',
            },
            'logical': {
                'Number series', 'Coding-Decoding', 'Blood Relations', 'Directions',
                'Syllogisms', 'Seating Arrangements', 'Puzzles',
            },
            'verbal': {
                'Grammar', 'Vocabulary', 'Sentence Correction',
                'Reading comprehension', 'Synonyms and Antonyms',
            },
        }
        for category, _ in AptitudeQuestion.CATEGORY_CHOICES:
            self.assertGreaterEqual(
                AptitudeQuestion.objects.filter(category=category, is_active=True).count(),
                10,
            )
            available_topics = set(
                AptitudeQuestion.objects.filter(category=category, is_active=True)
                .values_list('topic', flat=True)
            )
            self.assertTrue(
                required_topics[category].issubset(available_topics),
                f"Missing topics for {category}: {required_topics[category] - available_topics}",
            )
        question = AptitudeQuestion.objects.filter(is_active=True).first()
        question.options = ['only', 'three', 'options']
        with self.assertRaises(ValidationError):
            question.full_clean()
        selected = retrieve_questions(
            AptitudeAttempt.MODE_PRACTICE,
            AptitudeQuestion.CATEGORY_QUANTITATIVE,
            'Percentages',
        )
        self.assertGreaterEqual(len(selected), 2)
        self.assertLessEqual(len(selected), 10)
        self.assertTrue(all(q.category == 'quantitative' and q.topic == 'Percentages' for q in selected))

    def test_home_and_active_test_question_render(self):
        home = self.client.get(reverse('aptitude_home'))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, 'Quantitative aptitude')
        self.assertContains(home, 'Logical reasoning')
        self.assertContains(home, 'Verbal ability')
        self.assertContains(home, 'Practice by topic')

        attempt = self.start_test()
        item = attempt.questions.first()
        question_page = self.client.get(reverse('aptitude_question', args=[attempt.pk, item.order]))
        self.assertEqual(question_page.status_code, 200)
        self.assertContains(question_page, 'Time left')
        self.assertNotContains(question_page, item.explanation)

    def test_timed_tests_support_10_20_and_30_questions(self):
        for count, duration in ((10, '10'), (20, '20'), (30, '30')):
            attempt = self.start_test(duration, count)
            self.assertEqual(attempt.duration_minutes, int(duration))
            self.assertEqual(attempt.question_count, count)
            self.assertEqual(attempt.questions.count(), count)
            self.assertEqual(
                set(attempt.questions.values_list('category', flat=True)),
                {key for key, _ in AptitudeQuestion.CATEGORY_CHOICES},
            )
            self.assertEqual(
                attempt.questions.values('question_id').distinct().count(),
                count,
            )
            self.assertIsNotNone(attempt.expires_at)

    def test_topic_practice_can_be_marked_and_scored(self):
        self.client.post(reverse('aptitude_start'), {
            'mode': AptitudeAttempt.MODE_PRACTICE,
            'category': 'quantitative',
            'topic': 'Percentages',
            'duration_minutes': '10',
        })
        attempt = AptitudeAttempt.objects.get(user=self.user)
        item = attempt.questions.first()
        question_url = reverse('aptitude_question', args=[attempt.pk, item.order])

        response = self.client.post(question_url, {'action': 'mark'})
        self.assertEqual(response.status_code, 200)
        item.refresh_from_db()
        self.assertTrue(item.is_marked)

        response = self.client.post(question_url, {
            'action': 'finish',
            'selected_option': str(item.correct_option),
        })
        self.assertEqual(response.status_code, 302)
        attempt.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(attempt.status, AptitudeAttempt.STATUS_SUBMITTED)
        self.assertEqual(attempt.correct_count, 1)
        self.assertEqual(attempt.score, round(100 / attempt.question_count))
        self.assertTrue(item.was_correct)
        result = self.client.get(reverse('aptitude_result', args=[attempt.pk]))
        self.assertContains(result, item.explanation)
        self.assertContains(result, 'Topic breakdown')
        self.assertContains(result, 'accuracy')
        self.assertContains(result, '1</strong> correct')

    def test_csrf_protected_practice_and_timed_test_submissions(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)

        home = client.get(reverse('aptitude_home'))
        self.assertEqual(home.status_code, 200)
        self.assertIn('csrftoken', client.cookies)
        self.assertIn('no-store', home['Cache-Control'])
        token = self._csrf_token(home)

        practice_start = client.post(reverse('aptitude_start'), {
            'csrfmiddlewaretoken': token,
            'mode': AptitudeAttempt.MODE_PRACTICE,
            'category': 'quantitative',
            'topic': 'Percentages',
            'duration_minutes': '10',
        })
        self.assertEqual(practice_start.status_code, 302)
        practice = AptitudeAttempt.objects.filter(user=self.user).latest('started_at')
        practice_item = practice.questions.first()
        practice_url = reverse('aptitude_question', args=[practice.pk, practice_item.order])
        practice_page = client.get(practice_url)
        practice_token = self._csrf_token(practice_page)

        rejected = client.post(practice_url, {
            'action': 'finish',
            'selected_option': str(practice_item.correct_option),
            'csrfmiddlewaretoken': 'incorrect-token',
        })
        self.assertEqual(rejected.status_code, 403)
        practice.refresh_from_db()
        self.assertEqual(practice.status, AptitudeAttempt.STATUS_IN_PROGRESS)

        practice_submit = client.post(practice_url, {
            'action': 'finish',
            'selected_option': str(practice_item.correct_option),
            'csrfmiddlewaretoken': practice_token,
        })
        self.assertEqual(practice_submit.status_code, 302)
        practice.refresh_from_db()
        self.assertEqual(practice.status, AptitudeAttempt.STATUS_SUBMITTED)
        self.assertEqual(practice.correct_count, 1)

        # A fresh GET supplies the current masked token after the previous submission.
        home = client.get(reverse('aptitude_home'))
        timed_start = client.post(reverse('aptitude_start'), {
            'csrfmiddlewaretoken': self._csrf_token(home),
            'mode': AptitudeAttempt.MODE_TEST,
            'duration_minutes': '10',
            'question_count': '10',
        })
        self.assertEqual(timed_start.status_code, 302)
        timed = AptitudeAttempt.objects.filter(user=self.user, mode=AptitudeAttempt.MODE_TEST).latest('started_at')
        timed_item = timed.questions.first()
        timed_url = reverse('aptitude_question', args=[timed.pk, timed_item.order])
        timed_page = client.get(timed_url)
        timed_submit = client.post(timed_url, {
            'action': 'finish',
            'selected_option': str(timed_item.correct_option),
            'csrfmiddlewaretoken': self._csrf_token(timed_page),
        })
        self.assertEqual(timed_submit.status_code, 302)
        timed.refresh_from_db()
        self.assertEqual(timed.status, AptitudeAttempt.STATUS_SUBMITTED)
        self.assertEqual(timed.correct_count, 1)

    def test_invalid_test_size_and_answer_are_rejected(self):
        response = self.client.post(reverse('aptitude_start'), {
            'mode': AptitudeAttempt.MODE_TEST,
            'duration_minutes': '20',
            'question_count': '15',
        })
        self.assertRedirects(response, reverse('aptitude_home'))
        self.assertFalse(AptitudeAttempt.objects.filter(user=self.user).exists())

        self.client.post(reverse('aptitude_start'), {
            'mode': AptitudeAttempt.MODE_PRACTICE,
            'category': 'quantitative',
            'topic': 'Percentages',
            'duration_minutes': '10',
        })
        attempt = AptitudeAttempt.objects.get(user=self.user)
        item = attempt.questions.first()
        response = self.client.post(
            reverse('aptitude_question', args=[attempt.pk, item.order]),
            {'action': 'save', 'selected_option': '4'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose one of the listed answer options.')
        item.refresh_from_db()
        self.assertIsNone(item.selected_option)

    def test_expired_test_is_finalized_server_side(self):
        attempt = self.start_test()
        started_at = timezone.now() - timedelta(minutes=30)
        attempt.started_at = started_at
        attempt.expires_at = started_at + timedelta(minutes=attempt.duration_minutes)
        attempt.save(update_fields=['started_at', 'expires_at'])
        item = attempt.questions.first()
        response = self.client.post(
            reverse('aptitude_question', args=[attempt.pk, item.order]),
            {'action': 'save', 'selected_option': str(item.correct_option)},
        )
        self.assertRedirects(response, reverse('aptitude_result', args=[attempt.pk]))
        attempt.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(attempt.status, AptitudeAttempt.STATUS_SUBMITTED)
        self.assertEqual(attempt.correct_count, 0)
        self.assertEqual(attempt.score, 0)
        self.assertIsNotNone(attempt.submitted_at)
        self.assertIsNone(item.selected_option)
        result = self.client.get(reverse('aptitude_result', args=[attempt.pk]))
        self.assertContains(result, '20m 0s elapsed')

    def test_submitted_attempt_is_immutable(self):
        attempt = self.start_test()
        item = attempt.questions.first()
        self.client.post(reverse('aptitude_submit', args=[attempt.pk]))
        attempt.refresh_from_db()
        original_score = attempt.score
        item.refresh_from_db()
        with self.assertRaises(ValidationError):
            attempt.score = 99
            attempt.save()
        with self.assertRaises(ValidationError):
            item.selected_option = item.correct_option
            item.save()
        attempt.refresh_from_db()
        self.assertEqual(attempt.score, original_score)

    def test_attempt_pages_and_history_are_private(self):
        attempt = self.start_test()
        item = attempt.questions.first()
        self.client.force_login(self.other_user)
        question_url = reverse('aptitude_question', args=[attempt.pk, item.order])
        result_url = reverse('aptitude_result', args=[attempt.pk])
        self.assertEqual(self.client.get(question_url).status_code, 404)
        self.assertEqual(self.client.get(result_url).status_code, 404)
        history = self.client.get(reverse('aptitude_history'))
        self.assertNotContains(history, 'Mixed timed test')
        self.assertFalse(AptitudeAttemptQuestion.objects.filter(attempt__user=self.other_user).exists())
