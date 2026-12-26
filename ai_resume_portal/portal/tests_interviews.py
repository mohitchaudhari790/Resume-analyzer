from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .interview_evaluator import EVALUATOR_NAME
from .interview_evaluator import evaluate_answer
from .interview_question_generator import InterviewQuestionGenerator
from .models import (
    AptitudeAttempt, MockInterviewAnswer, MockInterviewQuestion, MockInterviewSession,
)


class InterviewQuestionGeneratorTests(TestCase):
    def test_requested_role_names_have_role_specific_question_banks(self):
        roles = [
            'Java Developer',
            'Python Developer',
            'Django Developer',
            'Full Stack Developer',
            'Data Analyst',
            'Machine Learning Engineer',
        ]
        for role in roles:
            with self.subTest(role=role):
                generator = InterviewQuestionGenerator([], role)
                self.assertGreaterEqual(len(generator.generate_role_based_questions()), 4)

    def test_requested_question_counts_are_filled_without_duplicates(self):
        for role in ['Java Developer', 'Data Analyst', 'An unfamiliar role']:
            for count in [1, 5, 10, 20]:
                with self.subTest(role=role, count=count):
                    questions = InterviewQuestionGenerator([], role).generate_interview_questions(count)
                    texts = [item['question'].casefold() for item in questions]
                    self.assertEqual(len(questions), count)
                    self.assertEqual(len(texts), len(set(texts)))


class MockInterviewFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='interviewee', password='safe-test-password')
        self.other_user = User.objects.create_user(username='another', password='safe-test-password')
        self.client.force_login(self.user)

    def create_session(self, user=None, status=MockInterviewSession.STATUS_IN_PROGRESS, target_role='Java Developer'):
        session = MockInterviewSession.objects.create(
            user=user or self.user,
            target_role=target_role,
            question_count=3,
            status=status,
            evaluator=EVALUATOR_NAME,
        )
        MockInterviewQuestion.objects.bulk_create([
            MockInterviewQuestion(
                session=session,
                order=number,
                text=f'Explain Java concept {number} and how you would use it.',
                skill='Java',
                difficulty='Medium',
            )
            for number in range(1, 4)
        ])
        return session

    def test_setup_creates_requested_questions_and_redirects_into_session(self):
        response = self.client.post(reverse('mock_interview_setup'), {
            'target_role': 'Java Developer',
            'difficulty': 'advanced',
            'skills': 'Java, SQL',
            'question_count': 10,
        })
        session = MockInterviewSession.objects.get(user=self.user)
        self.assertRedirects(
            response,
            reverse('mock_interview_question', args=[session.id, 1]),
        )
        questions = list(session.questions.all())
        self.assertEqual(len(questions), 10)
        self.assertEqual(len({question.text.casefold() for question in questions}), 10)
        self.assertEqual(session.skill_context, ['Java', 'SQL'])
        self.assertEqual(session.evaluator, EVALUATOR_NAME)
        self.assertEqual(session.difficulty, 'advanced')
        self.assertTrue(all(question.difficulty == 'Advanced' for question in questions))

    def test_answers_persist_across_navigation_and_finish_with_rule_based_report(self):
        session = self.create_session()
        answer_one = 'I used Java in a project, implemented a service, and measured a 20% result. I tested the change.'
        response = self.client.post(
            reverse('mock_interview_question', args=[session.id, 1]),
            {'answer': answer_one, 'action': 'next'},
        )
        self.assertRedirects(
            response,
            reverse('mock_interview_question', args=[session.id, 2]),
        )
        self.assertEqual(
            MockInterviewAnswer.objects.get(question=session.questions.get(order=1)).text,
            answer_one,
        )

        answer_two = 'For example, I designed and tested a Java project, then measured the result across two cases.'
        response = self.client.post(
            reverse('mock_interview_question', args=[session.id, 2]),
            {'answer': answer_two, 'action': 'finish'},
        )
        self.assertRedirects(response, reverse('mock_interview_report', args=[session.id]))
        session.refresh_from_db()
        self.assertEqual(session.status, MockInterviewSession.STATUS_COMPLETED)
        self.assertIsNotNone(session.score)
        self.assertEqual(session.evaluator, EVALUATOR_NAME)

        report = self.client.get(reverse('mock_interview_report', args=[session.id]))
        self.assertEqual(report.status_code, 200)
        self.assertContains(report, 'Rule-based rubric')
        self.assertContains(report, 'not an LLM')
        self.assertContains(report, answer_one)
        self.assertContains(report, answer_two)
        self.assertContains(report, 'Strengths across your answers')
        self.assertContains(report, 'Example of a stronger answer structure')
        self.assertContains(report, 'Technical correctness is not assessed')

    def test_setup_restricts_roles_difficulty_and_question_count(self):
        for data in [
            {'target_role': 'Unlisted Role', 'difficulty': 'beginner', 'question_count': 5},
            {'target_role': 'Java Developer', 'difficulty': 'expert', 'question_count': 5},
            {'target_role': 'Java Developer', 'difficulty': 'beginner', 'question_count': 7},
        ]:
            with self.subTest(data=data):
                response = self.client.post(reverse('mock_interview_setup'), data)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(MockInterviewSession.objects.filter(user=self.user).exists())

    def test_evaluator_returns_explained_rubric_and_never_claims_correctness(self):
        result = evaluate_answer(
            'Explain Java garbage collection and memory management.',
            'In a project, I tested Java memory behavior and measured the result.',
            'Java',
        )
        self.assertIn('score', result)
        self.assertGreaterEqual(result['score'], 0)
        self.assertLessEqual(result['score'], 100)
        self.assertIn('technical_correctness', result['components'])
        self.assertEqual(result['components']['technical_correctness'], 'Not assessed')
        self.assertIn('strengths', result)
        self.assertIn('missing_concepts', result)
        self.assertIn('improvements', result)
        self.assertIn('example_answer', result)

    def test_previous_and_save_and_leave_actions_persist_current_answer(self):
        session = self.create_session()
        self.client.post(
            reverse('mock_interview_question', args=[session.id, 1]),
            {'answer': 'First answer draft.', 'action': 'next'},
        )
        answer_two = 'A detailed response with a specific Java project example and a measured result.'
        response = self.client.post(
            reverse('mock_interview_question', args=[session.id, 2]),
            {'answer': answer_two, 'action': 'previous'},
        )
        self.assertRedirects(
            response,
            reverse('mock_interview_question', args=[session.id, 1]),
        )
        self.assertEqual(
            MockInterviewAnswer.objects.get(question=session.questions.get(order=2)).text,
            answer_two,
        )
        response = self.client.post(
            reverse('mock_interview_question', args=[session.id, 1]),
            {'answer': 'Saved before leaving.', 'action': 'leave'},
        )
        self.assertRedirects(response, reverse('mock_interview_history'))
        self.assertEqual(
            MockInterviewAnswer.objects.get(question=session.questions.get(order=1)).text,
            'Saved before leaving.',
        )

    def test_another_user_cannot_open_or_report_session(self):
        session = self.create_session(user=self.other_user)
        question_url = reverse('mock_interview_question', args=[session.id, 1])
        report_url = reverse('mock_interview_report', args=[session.id])
        self.assertEqual(self.client.get(question_url).status_code, 404)
        self.assertEqual(self.client.post(reverse('mock_interview_finish', args=[session.id])).status_code, 404)
        session.status = MockInterviewSession.STATUS_COMPLETED
        session.save(update_fields=['status'])
        self.assertEqual(self.client.get(report_url).status_code, 404)

    def test_interview_pages_require_authentication(self):
        self.client.logout()
        response = self.client.get(reverse('mock_interview_history'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_invalid_question_index_and_action_are_rejected(self):
        session = self.create_session()
        invalid_index = self.client.get(
            reverse('mock_interview_question', args=[session.id, session.question_count + 1])
        )
        self.assertEqual(invalid_index.status_code, 404)

        invalid_action = self.client.post(
            reverse('mock_interview_question', args=[session.id, 1]),
            {'answer': 'This answer must not be stored yet.', 'action': 'skip'},
        )
        self.assertEqual(invalid_action.status_code, 200)
        self.assertFalse(MockInterviewAnswer.objects.filter(question=session.questions.get(order=1)).exists())

    def test_setup_and_owned_history_pages_render(self):
        setup_response = self.client.get(reverse('mock_interview_setup'))
        self.assertEqual(setup_response.status_code, 200)
        self.assertContains(setup_response, 'Java Developer')

        self.create_session()
        history_response = self.client.get(reverse('mock_interview_history'))
        self.assertEqual(history_response.status_code, 200)
        self.assertContains(history_response, 'Java Developer')
        self.assertContains(history_response, 'Continue')

    def test_dashboard_shows_owned_interview_count_and_recent_real_history(self):
        completed_session = self.create_session(status=MockInterviewSession.STATUS_COMPLETED)
        completed_session.score = 84
        completed_session.save(update_fields=['score'])
        self.create_session(target_role='Python Developer')

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['mock_interview_count'], 2)
        self.assertEqual(len(response.context['recent_mock_interviews']), 2)
        self.assertContains(response, '2 saved interviews')
        self.assertContains(response, 'Java Developer')
        self.assertContains(response, 'Python Developer')
        self.assertContains(response, '84/100')
        self.assertContains(response, reverse('mock_interview_setup'))

    def test_dashboard_integrates_owned_aptitude_statistics_and_link(self):
        AptitudeAttempt.objects.create(
            user=self.user,
            mode=AptitudeAttempt.MODE_TEST,
            duration_minutes=10,
            status=AptitudeAttempt.STATUS_SUBMITTED,
            question_count=10,
            correct_count=8,
            score=80,
            submitted_at=timezone.now(),
        )
        AptitudeAttempt.objects.create(
            user=self.user,
            mode=AptitudeAttempt.MODE_PRACTICE,
            duration_minutes=10,
            question_count=5,
        )
        AptitudeAttempt.objects.create(
            user=self.other_user,
            mode=AptitudeAttempt.MODE_TEST,
            duration_minutes=10,
            status=AptitudeAttempt.STATUS_SUBMITTED,
            question_count=10,
            correct_count=2,
            score=20,
            submitted_at=timezone.now(),
        )

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['aptitude_attempt_count'], 2)
        self.assertEqual(response.context['aptitude_completed_count'], 1)
        self.assertEqual(response.context['aptitude_average_score'], 80)
        self.assertContains(response, 'Available')
        self.assertContains(response, '2 saved attempts')
        self.assertContains(response, '80% average score')
        self.assertContains(response, reverse('aptitude_home'))
        self.assertContains(response, 'Technical preparation')
        self.assertNotContains(response, 'Technical assessments and preparation history are not available yet.')
        self.assertContains(response, reverse('technical_dashboard'))
        self.assertContains(response, 'Tracking coming soon')
