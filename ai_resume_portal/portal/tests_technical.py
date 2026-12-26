import os
import re
import io
import json
from urllib.error import HTTPError
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    CodingProblem, CodingProblemBookmark, CodingProblemSubmission,
    TechnicalCodeSnippet, TechnicalCodeSubmission, TechnicalLessonProgress,
    TechnicalTeacherConversation,
)
from .technical_curriculum import COURSES, course_catalog
from .technical_services import (
    SpeechConfigurationError, SpeechProviderError, TeacherConfigurationError, TeacherProviderError,
    ask_teacher, compile_code, synthesize_speech, transcribe_audio,
)


class TechnicalPreparationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(username='tech-student', password='safe-test-password')
        self.other_user = User.objects.create_user(username='other-tech-student', password='safe-test-password')
        self.client.force_login(self.user)

    @staticmethod
    def csrf_token(response):
        match = re.search(rb'name="csrfmiddlewaretoken" value="([^"]+)"', response.content)
        if not match:
            raise AssertionError('Expected a rendered CSRF token.')
        return match.group(1).decode()

    def test_curriculum_covers_all_requested_languages_and_complete_lessons(self):
        self.assertEqual({slug for slug, _, _ in COURSES}, {
            'python', 'c', 'cpp', 'java', 'javascript', 'sql',
            'php', 'csharp', 'go', 'kotlin', 'typescript',
        })
        catalog = course_catalog()
        self.assertEqual(len(catalog), 11)
        for course in catalog:
            self.assertEqual(len(course['lessons']), 10)
            for lesson in course['lessons']:
                with self.subTest(course=course['slug'], lesson=lesson['slug']):
                    self.assertTrue(lesson['explanation'])
                    self.assertTrue(lesson['syntax'])
                    self.assertTrue(lesson['example'])
                    self.assertTrue(lesson['exercise'])
                    self.assertEqual(len(lesson['options']), 4)
                    self.assertIn(lesson['answer'], range(4))

    @patch('portal.technical_views.teacher_is_configured', return_value=False)
    @patch('portal.technical_views.compiler_is_configured', return_value=False)
    def test_dashboard_and_course_render_and_persist_student_progress(self, compiler_configured, teacher_configured):
        dashboard = self.client.get(reverse('technical_dashboard'))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, 'Programming courses')
        self.assertContains(dashboard, 'TypeScript')
        self.assertContains(dashboard, 'Connect your learning tools')
        self.assertContains(dashboard, reverse('technical_compiler'))

        course = self.client.get(reverse('technical_course', args=['python']))
        self.assertEqual(course.status_code, 200)
        self.assertContains(course, 'Technical interview preparation')
        lesson_url = reverse('technical_lesson', args=['python', 'fundamentals'])
        lesson = self.client.get(lesson_url)
        self.assertEqual(lesson.status_code, 200)
        self.assertContains(lesson, 'KNOWLEDGE CHECK')
        self.assertContains(lesson, 'Hello, CAREER AI!')

        response = self.client.post(lesson_url, {'action': 'quiz', 'answer': '0'})
        self.assertEqual(response.status_code, 200)
        record = TechnicalLessonProgress.objects.get(user=self.user, course_slug='python', lesson_slug='fundamentals')
        self.assertEqual(record.quiz_attempts, 1)
        self.assertEqual(record.quiz_correct, 1)
        self.assertContains(response, 'Correct')

        response = self.client.post(lesson_url, {'action': 'complete'})
        self.assertRedirects(response, reverse('technical_course', args=['python']))
        record.refresh_from_db()
        self.assertTrue(record.completed)

    def test_invalid_quiz_answer_does_not_increment_progress(self):
        response = self.client.post(
            reverse('technical_lesson', args=['java', 'functions']),
            {'action': 'quiz', 'answer': '8'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Select one of the listed answers.')
        progress = TechnicalLessonProgress.objects.get(user=self.user, course_slug='java', lesson_slug='functions')
        self.assertEqual(progress.quiz_attempts, 0)

    def test_progress_and_teacher_conversation_are_private(self):
        TechnicalLessonProgress.objects.create(
            user=self.other_user,
            course_slug='python',
            lesson_slug='fundamentals',
            completed=True,
        )
        conversation = TechnicalTeacherConversation.objects.create(
            user=self.other_user,
            course_slug='python',
            topic='functions',
            messages=[{'role': 'user', 'content': 'private note'}],
        )
        course = self.client.get(reverse('technical_course', args=['python']))
        self.assertContains(course, '0 of 10 lessons')
        self.assertNotContains(course, 'private note')
        self.assertEqual(
            self.client.get(reverse('technical_teacher_conversation', args=[conversation.pk])).status_code,
            404,
        )

    @patch('portal.technical_views.ask_teacher', return_value='A real provider response used by this test.')
    def test_teacher_chat_persists_context_and_messages(self, ask_teacher):
        response = self.client.post(reverse('technical_teacher'), {
            'course': 'python',
            'topic': 'functions',
            'language': 'en',
            'message': 'Explain return values.',
        })
        conversation = TechnicalTeacherConversation.objects.get(user=self.user)
        self.assertRedirects(response, reverse('technical_teacher_conversation', args=[conversation.pk]))
        self.assertEqual(conversation.course_slug, 'python')
        self.assertEqual(conversation.topic, 'functions')
        self.assertEqual(len(conversation.messages), 2)
        self.assertEqual(ask_teacher.call_args.args[0][-1]['content'], 'Explain return values.')

        response = self.client.post(reverse('technical_teacher_conversation', args=[conversation.pk]), {
            'course': 'python',
            'topic': 'functions',
            'language': 'hinglish',
            'message': 'Show one example.',
        })
        self.assertRedirects(response, reverse('technical_teacher_conversation', args=[conversation.pk]))
        conversation.refresh_from_db()
        self.assertEqual(conversation.language, 'hinglish')
        self.assertEqual(len(conversation.messages), 4)
        previous = ask_teacher.call_args.args[0]
        self.assertTrue(all(set(item) == {'role', 'content'} for item in previous))

    @patch.dict(os.environ, {'CAREER_AI_TEACHER_API_KEY': '', 'CAREER_AI_TEACHER_MODEL': ''})
    def test_missing_teacher_provider_is_explicit_and_never_fabricates_an_answer(self):
        response = self.client.post(reverse('technical_teacher'), {
            'course': 'python',
            'topic': 'variables',
            'language': 'en',
            'message': 'What is a variable?',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'CAREER_AI_TEACHER_API_KEY')
        self.assertFalse(TechnicalTeacherConversation.objects.filter(user=self.user).exists())

    @patch.dict(os.environ, {'CAREER_AI_COMPILER_URL': ''})
    def test_compiler_requires_a_real_provider_and_consent(self):
        response = self.client.get(reverse('technical_compiler'))
        self.assertContains(response, 'Execution provider not configured')
        response = self.client.post(reverse('technical_compiler'), {
            'language': 'python',
            'source_code': 'print(1 + 1)',
            'stdin': '',
            'send_to_provider': 'on',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'CAREER_AI_COMPILER_URL')
        self.assertNotContains(response, '<code>2</code>', html=False)

    @patch('portal.technical_views.compiler_is_configured', return_value=True)
    @patch('portal.technical_views.compile_code', return_value={
        'status': 'Accepted',
        'output': 'provider output',
        'time': '0.01',
        'memory': 1024,
    })
    def test_compiler_only_runs_after_explicit_consent(self, compile_mock, configured):
        without_consent = self.client.post(reverse('technical_compiler'), {
            'language': 'python',
            'source_code': 'print(1 + 1)',
            'stdin': '',
        })
        self.assertEqual(without_consent.status_code, 200)
        compile_mock.assert_not_called()

        with_consent = self.client.post(reverse('technical_compiler'), {
            'language': 'python',
            'source_code': 'print(1 + 1)',
            'stdin': '',
            'send_to_provider': 'on',
        })
        self.assertEqual(with_consent.status_code, 200)
        self.assertContains(with_consent, 'provider output')
        compile_mock.assert_called_once_with('python', 'print(1 + 1)', '')

    def test_csrf_is_required_for_lesson_progress_changes(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        lesson_url = reverse('technical_lesson', args=['python', 'fundamentals'])
        page = client.get(lesson_url)
        rejected = client.post(lesson_url, {'action': 'complete'})
        self.assertEqual(rejected.status_code, 403)
        accepted = client.post(lesson_url, {
            'action': 'complete',
            'csrfmiddlewaretoken': self.csrf_token(page),
        })
        self.assertEqual(accepted.status_code, 302)
        self.assertTrue(TechnicalLessonProgress.objects.get(user=self.user).completed)

    @patch.dict(os.environ, {
        'CAREER_AI_TEACHER_API_KEY': 'test-teacher-secret',
        'CAREER_AI_TEACHER_MODEL': 'test-model',
        'CAREER_AI_TEACHER_BASE_URL': 'https://teacher.example/v1',
    })
    @patch('portal.technical_services.urlopen')
    def test_teacher_provider_uses_server_credentials_and_requested_language(self, urlopen_mock):
        response_body = json.dumps({
            'choices': [{'message': {'content': 'A provider answer.'}}],
        }).encode()
        urlopen_mock.return_value = io.BytesIO(response_body)
        answer = ask_teacher(
            [{'role': 'user', 'content': 'Explain a loop.'}],
            'mr',
            'Python',
            'Loops',
        )
        self.assertEqual(answer, 'A provider answer.')
        request = urlopen_mock.call_args.args[0]
        self.assertEqual(request.headers['Authorization'], 'Bearer test-teacher-secret')
        payload = json.loads(request.data)
        self.assertIn('Marathi', payload['messages'][0]['content'])
        self.assertIn('Current course: Python', payload['messages'][0]['content'])

    @patch.dict(os.environ, {
        'CAREER_AI_TEACHER_API_KEY': 'test-teacher-secret',
        'CAREER_AI_TEACHER_MODEL': 'test-model',
        'CAREER_AI_TEACHER_BASE_URL': 'https://teacher.example/v1',
    })
    @patch('portal.technical_services.urlopen')
    def test_global_assistant_uses_career_persona_and_server_auth(self, urlopen_mock):
        urlopen_mock.return_value = io.BytesIO(json.dumps({
            'choices': [{'message': {'content': 'A career-focused answer.'}}],
        }).encode())

        answer = ask_teacher(
            [{'role': 'user', 'content': 'How can I prepare for an interview?'}],
            'hi',
            'CAREER AI Assistant',
            'dashboard · career preparation',
            assistant_type='global',
        )

        request = urlopen_mock.call_args.args[0]
        payload = json.loads(request.data)
        prompt = payload['messages'][0]['content']
        self.assertEqual(answer, 'A career-focused answer.')
        self.assertIn('career and placement-preparation assistant', prompt)
        self.assertIn('Hindi', prompt)

    def test_provider_authentication_errors_are_actionable_and_do_not_leak_keys(self):
        teacher_error = HTTPError('https://teacher.example/v1/chat/completions', 401, 'Unauthorized', {}, io.BytesIO())
        with patch.dict(os.environ, {
            'CAREER_AI_TEACHER_API_KEY': 'never-display-teacher-key',
            'CAREER_AI_TEACHER_MODEL': 'test-model',
        }), patch('portal.technical_services.urlopen', side_effect=teacher_error):
            with self.assertRaisesRegex(TeacherProviderError, 'rejected its configured credentials') as captured:
                ask_teacher([{'role': 'user', 'content': 'Question'}], 'en', 'Python', 'loops')
        self.assertNotIn('never-display-teacher-key', str(captured.exception))

        speech_error = HTTPError('https://speech.example/v1/audio/speech', 403, 'Forbidden', {}, io.BytesIO())
        with patch.dict(os.environ, {
            'CAREER_AI_SPEECH_API_KEY': 'never-display-speech-key',
            'CAREER_AI_SPEECH_BASE_URL': 'https://speech.example/v1',
        }), patch('portal.technical_services.urlopen', side_effect=speech_error):
            with self.assertRaisesRegex(SpeechProviderError, 'rejected its configured credentials') as captured:
                synthesize_speech('Answer', 'en')
        self.assertNotIn('never-display-speech-key', str(captured.exception))

    @patch.dict(os.environ, {
        'CAREER_AI_COMPILER_URL': 'https://compiler.example',
        'CAREER_AI_COMPILER_API_KEY': 'test-compiler-secret',
    })
    @patch('portal.technical_services.urlopen')
    def test_compiler_provider_receives_code_only_after_service_invocation(self, urlopen_mock):
        response_body = json.dumps({
            'status': {'description': 'Accepted'},
            'stdout': 'real provider result',
            'time': '0.01',
            'memory': 1024,
        }).encode()
        urlopen_mock.return_value = io.BytesIO(response_body)
        result = compile_code('python', 'print(2 + 2)', '')
        self.assertEqual(result['output'], 'real provider result')
        request = urlopen_mock.call_args.args[0]
        self.assertEqual(request.headers['X-auth-token'], 'test-compiler-secret')
        payload = json.loads(request.data)
        self.assertEqual(payload['source_code'], 'print(2 + 2)')
        self.assertEqual(payload['cpu_time_limit'], 3)
        self.assertEqual(payload['wall_time_limit'], 5)

    @patch('portal.technical_views.ask_teacher', return_value='Provider-backed answer.')
    def test_voice_turns_save_and_restore_private_context(self, ask_teacher_mock):
        response = self.client.post(
            reverse('technical_voice'),
            data=json.dumps({
                'action': 'ask',
                'message': 'Explain recursion.',
                'course': 'python',
                'language': 'en',
                'topic': 'recursion',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        conversation_id = response.json()['conversation_id']
        conversation = TechnicalTeacherConversation.objects.get(pk=conversation_id, user=self.user)
        self.assertEqual(len(conversation.messages), 2)

        response = self.client.post(
            reverse('technical_voice'),
            data=json.dumps({
                'action': 'ask',
                'message': 'Give me an example.',
                'course': 'python',
                'language': 'en',
                'topic': 'recursion',
                'conversation_id': conversation_id,
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(ask_teacher_mock.call_args.args[0]), 3)
        page = self.client.get(f"{reverse('technical_voice')}?conversation={conversation_id}")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Explain recursion.')
        self.assertContains(page, f'data-conversation-id="{conversation_id}"')

    def test_voice_conversation_isolation_and_csrf(self):
        private_conversation = TechnicalTeacherConversation.objects.create(
            user=self.other_user,
            course_slug='python',
            messages=[{'role': 'user', 'content': 'private voice history'}],
        )
        self.assertEqual(
            self.client.get(f"{reverse('technical_voice')}?conversation={private_conversation.pk}").status_code,
            404,
        )
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        rejected = client.post(
            reverse('technical_voice'),
            data=json.dumps({'action': 'ask', 'message': 'Hello'}),
            content_type='application/json',
        )
        self.assertEqual(rejected.status_code, 403)

    @patch('portal.technical_views.synthesize_speech', return_value=b'provider audio')
    @patch('portal.technical_views.transcribe_audio', return_value='Provider transcript.')
    def test_voice_endpoints_return_actual_provider_results(self, transcribe_mock, synthesize_mock):
        transcribed = self.client.post(reverse('technical_voice_transcribe'), {
            'audio': SimpleUploadedFile('question.webm', b'audio bytes', content_type='audio/webm'),
            'language': 'en',
        })
        self.assertEqual(transcribed.status_code, 200)
        self.assertEqual(transcribed.json()['transcript'], 'Provider transcript.')
        transcribe_mock.assert_called_once()

        spoken = self.client.post(
            reverse('technical_voice_speak'),
            data=json.dumps({'text': 'A real answer.', 'language': 'mr'}),
            content_type='application/json',
        )
        self.assertEqual(spoken.status_code, 200)
        self.assertEqual(spoken['Content-Type'], 'audio/mpeg')
        self.assertEqual(spoken.content, b'provider audio')
        synthesize_mock.assert_called_once_with('A real answer.', 'mr')

    @patch('portal.technical_views.synthesize_speech', return_value=b'provider audio')
    @patch('portal.technical_views.ask_teacher', return_value='Provider answer.')
    @patch('portal.technical_views.transcribe_audio', return_value='Provider transcript.')
    def test_voice_services_accept_all_supported_languages(
        self, transcribe_mock, ask_teacher_mock, synthesize_mock,
    ):
        for language in ('en', 'hi', 'hinglish', 'mr'):
            with self.subTest(language=language):
                transcript = self.client.post(reverse('technical_voice_transcribe'), {
                    'audio': SimpleUploadedFile(
                        f'question-{language}.webm', b'audio bytes', content_type='audio/webm',
                    ),
                    'language': language,
                })
                self.assertEqual(transcript.status_code, 200)

                answer = self.client.post(
                    reverse('technical_voice'),
                    data=json.dumps({
                        'action': 'ask',
                        'message': f'Question in {language}.',
                        'course': 'python',
                        'language': language,
                    }),
                    content_type='application/json',
                )
                self.assertEqual(answer.status_code, 200)

                spoken = self.client.post(
                    reverse('technical_voice_speak'),
                    data=json.dumps({'text': 'A real answer.', 'language': language}),
                    content_type='application/json',
                )
                self.assertEqual(spoken.status_code, 200)

        self.assertEqual(transcribe_mock.call_count, 4)
        self.assertEqual(ask_teacher_mock.call_count, 4)
        self.assertEqual(synthesize_mock.call_count, 4)

    @patch('portal.technical_views.synthesize_speech', side_effect=SpeechConfigurationError('TTS configuration required.'))
    @patch('portal.technical_views.ask_teacher', side_effect=TeacherConfigurationError('AI teacher configuration required.'))
    @patch('portal.technical_views.transcribe_audio', side_effect=SpeechConfigurationError('STT configuration required.'))
    def test_voice_provider_configuration_errors_are_explicit(
        self, transcribe_mock, ask_teacher_mock, synthesize_mock,
    ):
        transcript = self.client.post(reverse('technical_voice_transcribe'), {
            'audio': SimpleUploadedFile('question.webm', b'audio bytes', content_type='audio/webm'),
            'language': 'en',
        })
        self.assertEqual(transcript.status_code, 503)
        self.assertEqual(transcript.json()['error'], 'STT configuration required.')

        answer = self.client.post(
            reverse('technical_voice'),
            data=json.dumps({
                'action': 'ask',
                'message': 'Explain a loop.',
                'course': 'python',
                'language': 'en',
            }),
            content_type='application/json',
        )
        self.assertEqual(answer.status_code, 503)
        self.assertEqual(answer.json()['error'], 'AI teacher configuration required.')

        spoken = self.client.post(
            reverse('technical_voice_speak'),
            data=json.dumps({'text': 'A real answer.', 'language': 'en'}),
            content_type='application/json',
        )
        self.assertEqual(spoken.status_code, 503)
        self.assertEqual(spoken.json()['error'], 'TTS configuration required.')

    def test_voice_transcription_rejects_empty_and_unsupported_uploads(self):
        empty = self.client.post(reverse('technical_voice_transcribe'), {
            'audio': SimpleUploadedFile('empty.webm', b'', content_type='audio/webm'),
            'language': 'en',
        })
        self.assertEqual(empty.status_code, 400)
        unsupported = self.client.post(reverse('technical_voice_transcribe'), {
            'audio': SimpleUploadedFile('not-audio.txt', b'content', content_type='text/plain'),
            'language': 'en',
        })
        self.assertEqual(unsupported.status_code, 400)

    @patch.dict(os.environ, {
        'CAREER_AI_SPEECH_API_KEY': 'test-speech-key',
        'CAREER_AI_SPEECH_BASE_URL': 'https://speech.example/v1',
        'CAREER_AI_STT_MODEL': 'test-stt-model',
        'CAREER_AI_TTS_MODEL': 'tts-1',
        'CAREER_AI_TTS_VOICE': 'alloy',
    })
    @patch('portal.technical_services.urlopen')
    def test_speech_services_call_configured_provider_without_unsupported_tts_fields(self, urlopen_mock):
        urlopen_mock.side_effect = [
            io.BytesIO(json.dumps({'text': 'A real transcript.'}).encode()),
            io.BytesIO(b'real audio bytes'),
        ]
        transcript = transcribe_audio(b'encoded audio', 'question.webm', 'mr')
        audio = synthesize_speech('A provider response.', 'mr')
        self.assertEqual(transcript, 'A real transcript.')
        self.assertEqual(audio, b'real audio bytes')
        stt_request, tts_request = [call.args[0] for call in urlopen_mock.call_args_list]
        self.assertEqual(stt_request.headers['Authorization'], 'Bearer test-speech-key')
        self.assertEqual(tts_request.headers['Authorization'], 'Bearer test-speech-key')
        self.assertIn(b'name="language"\r\n\r\nmr', stt_request.data)
        self.assertEqual(json.loads(tts_request.data)['model'], 'tts-1')
        self.assertNotIn('instructions', json.loads(tts_request.data))

    @patch('portal.technical_views.synthesize_speech', return_value=b'provider speech bytes')
    @patch('portal.technical_views.ask_teacher')
    @patch('portal.technical_views.transcribe_audio', return_value='Explain Python lists.')
    def test_complete_voice_turn_transcribes_asks_with_context_and_returns_spoken_answer(
        self, transcribe_mock, ask_teacher_mock, synthesize_mock,
    ):
        ask_teacher_mock.side_effect = ['A list stores ordered values.', 'Lists can be changed after creation.']
        transcript = self.client.post(reverse('technical_voice_transcribe'), {
            'audio': SimpleUploadedFile('question.webm', b'encoded voice input', content_type='audio/webm'),
            'language': 'en',
        })
        self.assertEqual(transcript.status_code, 200)

        first_answer = self.client.post(
            reverse('technical_voice'),
            data=json.dumps({
                'action': 'ask',
                'message': transcript.json()['transcript'],
                'course': 'career-assistant',
                'language': 'en',
                'topic': 'technical dashboard',
            }),
            content_type='application/json',
        )
        self.assertEqual(first_answer.status_code, 200)
        conversation_id = first_answer.json()['conversation_id']
        self.assertEqual(
            TechnicalTeacherConversation.objects.get(pk=conversation_id).course_slug,
            'career-assistant',
        )
        first_audio = self.client.post(
            reverse('technical_voice_speak'),
            data=json.dumps({'text': first_answer.json()['answer'], 'language': 'en'}),
            content_type='application/json',
        )
        self.assertEqual(first_audio.status_code, 200)
        self.assertEqual(first_audio.content, b'provider speech bytes')

        follow_up = self.client.post(
            reverse('technical_voice'),
            data=json.dumps({
                'action': 'ask',
                'message': 'Can lists be changed?',
                'course': 'career-assistant',
                'language': 'en',
                'topic': 'technical dashboard',
                'conversation_id': conversation_id,
            }),
            content_type='application/json',
        )
        self.assertEqual(follow_up.status_code, 200)
        self.assertEqual(follow_up.json()['conversation_id'], conversation_id)

        follow_up_audio = self.client.post(
            reverse('technical_voice_speak'),
            data=json.dumps({'text': follow_up.json()['answer'], 'language': 'en'}),
            content_type='application/json',
        )
        self.assertEqual(follow_up_audio.status_code, 200)
        self.assertEqual(ask_teacher_mock.call_count, 2)
        self.assertEqual(len(ask_teacher_mock.call_args_list[1].args[0]), 3)
        self.assertEqual(ask_teacher_mock.call_args_list[1].kwargs['assistant_type'], 'global')
        self.assertEqual(synthesize_mock.call_count, 2)
        self.assertEqual(transcribe_mock.call_count, 1)

    def test_code_snippets_are_private_to_the_owner(self):
        snippet = TechnicalCodeSnippet.objects.create(
            user=self.other_user,
            title='Private sample',
            language='python',
            source_code='print("private")',
        )
        response = self.client.get(f"{reverse('technical_compiler')}?snippet={snippet.pk}")
        self.assertEqual(response.status_code, 404)

    @patch('portal.technical_views.compiler_is_configured', return_value=True)
    @patch('portal.technical_views.compile_code', return_value={
        'status': 'Accepted',
        'output': 'provider output',
        'time': '0.01',
        'memory': 1024,
    })
    def test_compiler_saves_owned_submission_history(self, compile_mock, configured):
        response = self.client.post(reverse('technical_compiler'), {
            'action': 'run',
            'language': 'python',
            'source_code': 'print(1)',
            'stdin': '',
            'send_to_provider': 'on',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'provider output')
        compile_mock.assert_called_once_with('python', 'print(1)', '')
        self.assertTrue(TechnicalCodeSubmission.objects.filter(
            user=self.user,
            status='Accepted',
            output='provider output',
        ).exists())
        self.client.force_login(self.other_user)
        response = self.client.get(reverse('technical_compiler'))
        self.assertNotContains(response, 'provider output')

    def test_arena_requires_consent_and_evaluates_only_public_cases(self):
        problem = CodingProblem.objects.create(
            slug='test-array-sum',
            title='Array sum',
            category='arrays',
            difficulty='easy',
            description='Print the sum of input values.',
            sample_input='3\n1 2 3\n',
            sample_output='6\n',
            public_test_cases=[
                {'input': '3\n1 2 3\n', 'expected': '6\n'},
                {'input': '2\n-1 4\n', 'expected': '3\n'},
            ],
            starter_code={'python': 'print(0)'},
        )
        url = reverse('technical_problem', args=[problem.slug])
        request_data = {
            'action': 'submit',
            'language': 'python',
            'source_code': 'print(sum(map(int, input().split())))',
        }
        with patch('portal.technical_views.compile_code') as compile_mock:
            no_consent = self.client.post(url, request_data)
            self.assertContains(no_consent, 'Confirm that your code')
            compile_mock.assert_not_called()
            request_data['send_to_provider'] = 'on'
            compile_mock.side_effect = [
                {'status': 'Accepted', 'output': '6', 'time': '0.01'},
                {'status': 'Accepted', 'output': '3', 'time': '0.01'},
            ]
            response = self.client.post(url, request_data)
        self.assertContains(response, 'Accepted')
        self.assertContains(response, 'No hidden tests are run.')
        self.assertEqual(compile_mock.call_count, 2)
        attempt = CodingProblemSubmission.objects.get(user=self.user, problem=problem)
        self.assertEqual((attempt.status, attempt.passed_count, attempt.total_count), ('Accepted', 2, 2))
        self.assertEqual(attempt.source_code, request_data['source_code'])

    def test_arena_rejects_bad_test_data_and_keeps_attempts_private(self):
        problem = CodingProblem.objects.create(
            slug='bad-public-tests',
            title='Bad tests',
            category='arrays',
            difficulty='medium',
            description='A test problem.',
            public_test_cases=[{'input': 42, 'expected': '42'}],
        )
        with patch('portal.technical_views.compile_code') as compile_mock:
            response = self.client.post(
                reverse('technical_problem', args=[problem.slug]),
                {
                    'action': 'submit',
                    'language': 'python',
                    'source_code': 'print(42)',
                    'send_to_provider': 'on',
                },
            )
        self.assertContains(response, 'no public test cases')
        compile_mock.assert_not_called()
        CodingProblemSubmission.objects.create(
            user=self.other_user,
            problem=problem,
            language='python',
            source_code='print("secret")',
            status='Wrong Answer',
            total_count=1,
        )
        response = self.client.get(reverse('technical_problem', args=[problem.slug]))
        self.assertNotContains(response, 'print("secret")')
        self.assertFalse(CodingProblemSubmission.objects.filter(user=self.user, problem=problem).exists())
        self.assertFalse(CodingProblemBookmark.objects.filter(user=self.user, problem=problem).exists())

    def test_arena_reports_wrong_answers_and_enforces_provider_rate_limit(self):
        problem = CodingProblem.objects.create(
            slug='wrong-answer-test',
            title='Wrong answer test',
            category='searching',
            difficulty='medium',
            description='Return the target index.',
            public_test_cases=[
                {'input': '2 1 2\n2\n', 'expected': '1\n'},
                {'input': '3 1 2 3\n3\n', 'expected': '2\n'},
            ],
        )
        post_data = {
            'action': 'submit',
            'language': 'python',
            'source_code': 'print(0)',
            'send_to_provider': 'on',
        }
        with patch('portal.technical_views.compile_code', side_effect=[
            {'status': 'Accepted', 'output': '0', 'time': '0.01'},
            {'status': 'Accepted', 'output': '2', 'time': '0.01'},
        ]):
            response = self.client.post(reverse('technical_problem', args=[problem.slug]), post_data)
        self.assertContains(response, 'Wrong Answer')
        self.assertEqual(
            CodingProblemSubmission.objects.get(user=self.user, problem=problem).status,
            'Wrong Answer',
        )
        attempt = CodingProblemSubmission.objects.get(user=self.user, problem=problem)
        self.assertEqual((attempt.passed_count, attempt.total_count), (1, 2))
        self.assertContains(response, '1/2')
        with patch('portal.technical_views._allow_rate', return_value=False):
            with patch('portal.technical_views.compile_code') as compile_mock:
                limited = self.client.post(reverse('technical_problem', args=[problem.slug]), post_data)
        self.assertContains(limited, 'Submission limit reached')
        compile_mock.assert_not_called()

    def test_seeded_arena_catalog_covers_categories_and_all_difficulties(self):
        problems = CodingProblem.objects.filter(is_active=True)
        self.assertEqual(problems.count(), 12)
        self.assertEqual(
            set(problems.values_list('category', flat=True)),
            {category for category, _ in CodingProblem.CATEGORY_CHOICES},
        )
        self.assertEqual(
            set(problems.values_list('difficulty', flat=True)),
            {difficulty for difficulty, _ in CodingProblem.DIFFICULTY_CHOICES},
        )
        for problem in problems:
            with self.subTest(problem=problem.slug):
                self.assertTrue(problem.public_test_cases)
                self.assertTrue(problem.starter_code)
                self.assertTrue(problem.description)

    def test_bookmark_toggle_and_bookmark_filter_are_account_scoped(self):
        problem = CodingProblem.objects.create(
            slug='bookmark-test',
            title='Bookmark test',
            category='arrays',
            difficulty='easy',
            description='A bookmark test problem.',
            public_test_cases=[{'input': '', 'expected': ''}],
        )
        url = reverse('technical_problem', args=[problem.slug])
        self.client.post(url, {'action': 'bookmark'})
        self.assertTrue(CodingProblemBookmark.objects.filter(user=self.user, problem=problem).exists())
        response = self.client.get(f"{reverse('technical_arena')}?bookmarks=1")
        self.assertContains(response, 'Bookmark test')
        self.client.force_login(self.other_user)
        response = self.client.get(f"{reverse('technical_arena')}?bookmarks=1")
        self.assertNotContains(response, 'Bookmark test')
