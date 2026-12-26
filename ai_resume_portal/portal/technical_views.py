import json

from django.core.cache import cache
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.cache import never_cache

from .models import (
    CodingProblem, CodingProblemBookmark, CodingProblemSubmission,
    TechnicalCodeSnippet, TechnicalCodeSubmission, TechnicalLessonProgress,
    TechnicalTeacherConversation,
)
from .technical_curriculum import COURSES, EXAMPLES, get_course
from .technical_forms import CodeSnippetForm, CompilerForm, TeacherQuestionForm
from .technical_services import (
    CompilerConfigurationError,
    CompilerProviderError,
    SpeechConfigurationError,
    SpeechProviderError,
    TeacherConfigurationError,
    TeacherProviderError,
    ask_teacher,
    compile_code,
    compiler_is_configured,
    speech_is_configured,
    synthesize_speech,
    teacher_is_configured,
    transcribe_audio,
)


LANGUAGE_TITLES = {slug: title for slug, title, _ in COURSES}
GLOBAL_ASSISTANT_COURSE = 'career-assistant'
LANGUAGE_TITLES[GLOBAL_ASSISTANT_COURSE] = 'CAREER AI Assistant'


def _progress_map(user, course_slug=None):
    rows = TechnicalLessonProgress.objects.filter(user=user)
    if course_slug:
        rows = rows.filter(course_slug=course_slug)
    return {
        (row.course_slug, row.lesson_slug): row.completed
        for row in rows
    }


@login_required
@never_cache
def technical_dashboard(request):
    courses = get_course_catalog(request.user)
    total_lessons = sum(course['lesson_count'] for course in courses)
    completed_lessons = sum(course['completed_count'] for course in courses)
    conversations = list(TechnicalTeacherConversation.objects.filter(user=request.user)[:5])
    for conversation in conversations:
        conversation.course_title = LANGUAGE_TITLES.get(conversation.course_slug, conversation.course_slug)
    return render(request, 'portal/technical_dashboard.html', {
        'courses': courses,
        'total_lessons': total_lessons,
        'completed_lessons': completed_lessons,
        'overall_progress': round(completed_lessons * 100 / total_lessons) if total_lessons else 0,
        'conversations': conversations,
        'teacher_configured': teacher_is_configured(),
        'compiler_configured': compiler_is_configured(),
        'voice_configured': speech_is_configured() and teacher_is_configured(),
        'problem_count': CodingProblem.objects.filter(is_active=True).count(),
    })


def get_course_catalog(user):
    from .technical_curriculum import course_catalog
    return course_catalog(_progress_map(user))


@login_required
@never_cache
def technical_course(request, course_slug):
    course = get_course(course_slug, _progress_map(request.user, course_slug))
    if course is None:
        raise Http404('Course not found.')
    progress_by_slug = {
        row.lesson_slug: row
        for row in TechnicalLessonProgress.objects.filter(user=request.user, course_slug=course_slug)
    }
    for lesson in course['lessons']:
        progress = progress_by_slug.get(lesson['slug'])
        lesson['quiz_attempts'] = progress.quiz_attempts if progress else 0
        lesson['quiz_correct'] = progress.quiz_correct if progress else 0
    next_lesson = next((lesson for lesson in course['lessons'] if not lesson['completed']), None)
    return render(request, 'portal/technical_course.html', {
        'course': course,
        'next_lesson': next_lesson,
        'teacher_configured': teacher_is_configured(),
    })


@login_required
@never_cache
def technical_lesson(request, course_slug, lesson_slug):
    course = get_course(course_slug, _progress_map(request.user, course_slug))
    if course is None:
        raise Http404('Course not found.')
    lesson = next((item for item in course['lessons'] if item['slug'] == lesson_slug), None)
    if lesson is None:
        raise Http404('Lesson not found.')

    feedback_message = None
    quiz_result = None
    selected_answer = None
    if request.method == 'POST':
        action = request.POST.get('action')
        progress, _ = TechnicalLessonProgress.objects.get_or_create(
            user=request.user,
            course_slug=course_slug,
            lesson_slug=lesson_slug,
        )
        if action == 'complete':
            progress.completed = True
            progress.save(update_fields=['completed', 'updated_at'])
            messages.success(request, 'Lesson marked complete. Your course progress is saved.')
            return redirect('technical_course', course_slug=course_slug)
        if action == 'quiz':
            try:
                selected_answer = int(request.POST.get('answer', ''))
            except (TypeError, ValueError):
                selected_answer = -1
            if selected_answer not in range(len(lesson['options'])):
                feedback_message = 'Select one of the listed answers.'
            else:
                progress.quiz_attempts += 1
                is_correct = selected_answer == lesson['answer']
                progress.quiz_correct += int(is_correct)
                progress.save(update_fields=['quiz_attempts', 'quiz_correct', 'updated_at'])
                quiz_result = {
                    'correct': is_correct,
                    'explanation': lesson['quiz_explanation'],
                }
        else:
            feedback_message = 'Choose a valid lesson action.'
        lesson['completed'] = progress.completed

    progress_record = TechnicalLessonProgress.objects.filter(
        user=request.user,
        course_slug=course_slug,
        lesson_slug=lesson_slug,
    ).first()
    return render(request, 'portal/technical_lesson.html', {
        'course': course,
        'lesson': lesson,
        'feedback_message': feedback_message,
        'quiz_result': quiz_result,
        'selected_answer': selected_answer,
        'progress_record': progress_record,
        'teacher_configured': teacher_is_configured(),
    })


@login_required
@never_cache
def technical_teacher(request, conversation_id=None):
    conversation = None
    if conversation_id is not None:
        conversation = get_object_or_404(
            TechnicalTeacherConversation,
            pk=conversation_id,
            user=request.user,
        )

    if request.method == 'POST':
        form = TeacherQuestionForm(request.POST)
        if form.is_valid():
            course_slug = form.cleaned_data['course']
            if conversation and course_slug != conversation.course_slug:
                form.add_error('course', 'This conversation stays with its original course.')
            else:
                topic = form.cleaned_data['topic'].strip()
                language = form.cleaned_data['language']
                user_message = form.cleaned_data['message'].strip()
                if conversation is None:
                    old_messages = []
                    course_slug_for_call = course_slug
                    topic_for_call = topic
                    language_for_call = language
                else:
                    old_messages = conversation.messages
                    course_slug_for_call = conversation.course_slug
                    topic_for_call = topic or conversation.topic
                    language_for_call = language

                try:
                    provider_history = [
                        {'role': item['role'], 'content': item['content']}
                        for item in old_messages
                    ]
                    answer = ask_teacher(
                        [*provider_history, {'role': 'user', 'content': user_message}],
                        language_for_call,
                        LANGUAGE_TITLES[course_slug_for_call],
                        topic_for_call,
                    )
                except TeacherConfigurationError as error:
                    form.add_error(None, str(error))
                except TeacherProviderError as error:
                    form.add_error(None, str(error))
                else:
                    if conversation is None:
                        conversation = TechnicalTeacherConversation(
                            user=request.user,
                            course_slug=course_slug_for_call,
                        )
                    conversation.topic = topic_for_call
                    conversation.language = language_for_call
                    conversation.messages = [
                        *old_messages,
                        {'role': 'user', 'content': user_message, 'created_at': timezone.now().isoformat()},
                        {'role': 'assistant', 'content': answer, 'created_at': timezone.now().isoformat()},
                    ][-30:]
                    conversation.save()
                    return redirect('technical_teacher_conversation', conversation_id=conversation.pk)
    else:
        initial = {}
        if conversation:
            initial = {
                'course': conversation.course_slug,
                'topic': conversation.topic,
                'language': conversation.language,
            }
        else:
            initial = {
                'course': request.GET.get('course', 'python'),
                'topic': request.GET.get('topic', ''),
                'language': request.GET.get('language', 'en'),
            }
        form = TeacherQuestionForm(initial=initial)

    return render(request, 'portal/technical_teacher.html', {
        'form': form,
        'conversation': conversation,
        'teacher_configured': teacher_is_configured(),
        'course_titles': LANGUAGE_TITLES,
    })


@login_required
@never_cache
def technical_compiler(request):
    result = None
    provider_error = None
    latest_submissions = TechnicalCodeSubmission.objects.filter(user=request.user)[:10]
    snippets = TechnicalCodeSnippet.objects.filter(user=request.user)[:15]
    latest_submissions = list(latest_submissions)
    for submission in latest_submissions:
        submission.language_title = LANGUAGE_TITLES.get(submission.language, submission.language)
    snippets = list(snippets)
    selected_snippet = None
    default_language = request.GET.get('language', 'python')
    if default_language not in LANGUAGE_TITLES:
        default_language = 'python'
    action = (request.POST.get('action') or 'run') if request.method == 'POST' else None
    if request.method == 'POST' and action not in {'run', 'save_snippet'}:
        provider_error = 'Choose a valid compiler action.'
    if request.method == 'POST' and action == 'save_snippet':
        snippet_form = CodeSnippetForm(request.POST)
        if snippet_form.is_valid():
            saved = TechnicalCodeSnippet.objects.create(
                user=request.user,
                title=snippet_form.cleaned_data['title'],
                language=snippet_form.cleaned_data['language'],
                source_code=snippet_form.cleaned_data['source_code'],
            )
            messages.success(request, 'Code snippet saved to your account.')
            return redirect(f'{reverse("technical_compiler")}?snippet={saved.pk}')
    else:
        snippet_form = CodeSnippetForm()

    if request.method == 'GET' and request.GET.get('snippet'):
        selected_snippet = get_object_or_404(
            TechnicalCodeSnippet,
            pk=request.GET['snippet'],
            user=request.user,
        )
        default_language = selected_snippet.language
        initial_source = selected_snippet.source_code
    else:
        initial_source = request.POST.get(
            'source_code',
            EXAMPLES.get(default_language, [''])[0],
        )
    form = CompilerForm(
        request.POST if request.method == 'POST' and action == 'run' else None,
        initial={
            'language': default_language,
            'source_code': initial_source,
            'snippet_title': selected_snippet.title if selected_snippet else '',
        },
    )
    if request.method == 'POST' and action == 'run' and form.is_valid():
        if not _allow_rate(request.user, 'compiler', 8):
            provider_error = 'Run limit reached. Wait a minute before submitting more code.'
        else:
            snippet_id = request.POST.get('snippet_id')
            snippet = None
            if snippet_id:
                snippet = TechnicalCodeSnippet.objects.filter(pk=snippet_id, user=request.user).first()
            try:
                result = compile_code(
                    form.cleaned_data['language'],
                    form.cleaned_data['source_code'],
                    form.cleaned_data['stdin'],
                )
            except CompilerConfigurationError as error:
                provider_error = str(error)
            except CompilerProviderError as error:
                provider_error = str(error)
                result = {'status': 'Provider error', 'output': provider_error, 'time': None, 'memory': None}
            if result is not None:
                TechnicalCodeSubmission.objects.create(
                    user=request.user,
                    snippet=snippet,
                    language=form.cleaned_data['language'],
                    source_code=form.cleaned_data['source_code'],
                    status=result['status'],
                    output=result['output'],
                    runtime_seconds=str(result['time'] or ''),
                )
                latest_submissions = list(
                    TechnicalCodeSubmission.objects.filter(user=request.user)[:10]
                )
                for submission in latest_submissions:
                    submission.language_title = LANGUAGE_TITLES.get(
                        submission.language,
                        submission.language,
                    )

    return render(request, 'portal/technical_compiler.html', {
        'form': form,
        'snippet_form': snippet_form,
        'snippets': snippets,
        'selected_snippet': selected_snippet,
        'latest_submissions': latest_submissions,
        'result': result,
        'provider_error': provider_error,
        'compiler_configured': compiler_is_configured(),
        'starter_codes': {slug: examples[0] for slug, examples in EXAMPLES.items()},
    })


@login_required
@never_cache
def technical_conversations(request):
    conversations = list(TechnicalTeacherConversation.objects.filter(user=request.user))
    for conversation in conversations:
        conversation.course_title = LANGUAGE_TITLES.get(conversation.course_slug, conversation.course_slug)
    return render(request, 'portal/technical_conversations.html', {
        'conversations': conversations,
        'course_titles': LANGUAGE_TITLES,
    })


def _allow_rate(user, operation, limit):
    key = f'technical:{operation}:{user.pk}:{timezone.now().strftime("%Y%m%d%H%M")}'
    if cache.add(key, 1, timeout=70):
        return True
    try:
        return cache.incr(key) <= limit
    except ValueError:
        return False


@login_required
@never_cache
def technical_voice(request):
    if request.method == 'POST':
        try:
            payload = json.loads(request.body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return JsonResponse({'error': 'Invalid request payload.'}, status=400)
        if not isinstance(payload, dict) or payload.get('action') != 'ask':
            return JsonResponse({'error': 'Choose a valid voice teacher action.'}, status=400)
        message = payload.get('message', '')
        course_slug = payload.get('course', 'python')
        language = payload.get('language', 'en')
        topic = payload.get('topic', '')
        if not isinstance(message, str) or not message.strip() or len(message) > 4000:
            return JsonResponse({'error': 'Question must be between 1 and 4,000 characters.'}, status=400)
        if not isinstance(topic, str) or len(topic) > 120:
            return JsonResponse({'error': 'Topic must be no longer than 120 characters.'}, status=400)
        if course_slug not in LANGUAGE_TITLES or language not in {'en', 'hi', 'hinglish', 'mr'}:
            return JsonResponse({'error': 'Choose a supported course and response language.'}, status=400)
        if not _allow_rate(request.user, 'voice_chat', 8):
            return JsonResponse({'error': 'Voice teacher request limit reached. Try again in a minute.'}, status=429)
        conversation_id = payload.get('conversation_id')
        conversation = None
        if conversation_id:
            if not isinstance(conversation_id, int) or isinstance(conversation_id, bool):
                return JsonResponse({'error': 'Choose a valid conversation.'}, status=400)
            conversation = get_object_or_404(
                TechnicalTeacherConversation,
                pk=conversation_id,
                user=request.user,
            )
            if conversation.course_slug != course_slug:
                return JsonResponse({'error': 'Conversation course does not match.'}, status=400)
        old_messages = conversation.messages if conversation else []
        try:
            answer = ask_teacher(
                [{'role': item['role'], 'content': item['content']} for item in old_messages]
                + [{'role': 'user', 'content': message.strip()}],
                language,
                LANGUAGE_TITLES[course_slug],
                topic or (conversation.topic if conversation else ''),
                assistant_type='global' if course_slug == GLOBAL_ASSISTANT_COURSE else 'programming',
            )
        except (TeacherConfigurationError, TeacherProviderError) as error:
            return JsonResponse({'error': str(error)}, status=503)
        now = timezone.now().isoformat()
        if conversation is None:
            conversation = TechnicalTeacherConversation(user=request.user, course_slug=course_slug)
        conversation.topic = (topic or conversation.topic)[:120]
        conversation.language = language
        conversation.messages = [
            *old_messages,
            {'role': 'user', 'content': message.strip(), 'created_at': now},
            {'role': 'assistant', 'content': answer, 'created_at': now},
        ][-30:]
        conversation.save()
        return JsonResponse({
            'answer': answer,
            'conversation_id': conversation.pk,
            'transcript': message.strip(),
        })

    voice_conversation = None
    requested_conversation = request.GET.get('conversation')
    if requested_conversation:
        voice_conversation = get_object_or_404(
            TechnicalTeacherConversation,
            pk=requested_conversation,
            user=request.user,
        )
    initial_messages = voice_conversation.messages if voice_conversation else []
    return render(request, 'portal/technical_voice.html', {
        'courses': COURSES,
        'voice_languages': TechnicalTeacherConversation.LANGUAGE_CHOICES,
        'teacher_configured': teacher_is_configured(),
        'speech_configured': speech_is_configured(),
        'recent_conversations': TechnicalTeacherConversation.objects.filter(user=request.user)[:8],
        'voice_conversation': voice_conversation,
        'initial_messages': initial_messages,
    })


@login_required
@never_cache
def technical_voice_transcribe(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required.'}, status=405)
    if not _allow_rate(request.user, 'voice_stt', 10):
        return JsonResponse({'error': 'Speech recognition limit reached. Try again in a minute.'}, status=429)
    audio = request.FILES.get('audio')
    language = request.POST.get('language', 'en')
    if audio is None or audio.size == 0 or audio.size > 5 * 1024 * 1024:
        return JsonResponse({'error': 'Attach a non-empty recording no larger than 5 MB.'}, status=400)
    extension = audio.name.rsplit('.', 1)[-1].lower() if '.' in audio.name else ''
    if extension not in {'webm', 'wav', 'mp3', 'm4a', 'ogg'}:
        return JsonResponse({'error': 'Use a supported audio recording format.'}, status=400)
    if language not in {'en', 'hi', 'hinglish', 'mr'}:
        return JsonResponse({'error': 'Choose a supported language.'}, status=400)
    try:
        transcript = transcribe_audio(audio.read(5 * 1024 * 1024 + 1), audio.name, language)
    except SpeechConfigurationError as error:
        return JsonResponse({'error': str(error)}, status=503)
    except (SpeechProviderError, ValueError) as error:
        return JsonResponse({'error': str(error)}, status=502)
    return JsonResponse({'transcript': transcript})


@login_required
@never_cache
def technical_voice_speak(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required.'}, status=405)
    if not _allow_rate(request.user, 'voice_tts', 10):
        return JsonResponse({'error': 'Speech generation limit reached. Try again in a minute.'}, status=429)
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid request payload.'}, status=400)
    if not isinstance(payload, dict):
        return JsonResponse({'error': 'Invalid request payload.'}, status=400)
    text = payload.get('text', '')
    language = payload.get('language', 'en')
    if not isinstance(text, str) or not text.strip() or len(text) > 12000:
        return JsonResponse({'error': 'Speech text must be between 1 and 12,000 characters.'}, status=400)
    if language not in {'en', 'hi', 'hinglish', 'mr'}:
        return JsonResponse({'error': 'Choose a supported language.'}, status=400)
    try:
        audio = synthesize_speech(text.strip(), language)
    except SpeechConfigurationError as error:
        return JsonResponse({'error': str(error)}, status=503)
    except (SpeechProviderError, ValueError) as error:
        return JsonResponse({'error': str(error)}, status=502)
    return HttpResponse(audio, content_type='audio/mpeg')


@login_required
@never_cache
def technical_arena(request):
    problems = CodingProblem.objects.filter(is_active=True)
    category = request.GET.get('category', '')
    difficulty = request.GET.get('difficulty', '')
    if category in dict(CodingProblem.CATEGORY_CHOICES):
        problems = problems.filter(category=category)
    if difficulty in dict(CodingProblem.DIFFICULTY_CHOICES):
        problems = problems.filter(difficulty=difficulty)
    if request.GET.get('bookmarks') == '1':
        problems = problems.filter(bookmarks__user=request.user)
    bookmarked_ids = set(CodingProblemBookmark.objects.filter(
        user=request.user,
        problem__in=problems,
    ).values_list('problem_id', flat=True))
    for problem in problems:
        problem.is_bookmarked = problem.pk in bookmarked_ids
    active_problems = list(CodingProblem.objects.filter(is_active=True).order_by('slug'))
    daily_problem = active_problems[timezone.localdate().toordinal() % len(active_problems)] if active_problems else None
    return render(request, 'portal/technical_arena.html', {
        'problems': problems,
        'categories': CodingProblem.CATEGORY_CHOICES,
        'difficulties': CodingProblem.DIFFICULTY_CHOICES,
        'selected_category': category,
        'selected_difficulty': difficulty,
        'daily_problem': daily_problem,
        'completed_problems': CodingProblemSubmission.objects.filter(
            user=request.user,
            status='Accepted',
        ).values('problem_id').distinct().count(),
    })


@login_required
@never_cache
def technical_problem(request, problem_slug):
    problem = get_object_or_404(CodingProblem, slug=problem_slug, is_active=True)
    submission_result = None
    provider_error = None
    supported_languages = dict((slug, title) for slug, title, _ in COURSES)
    starter_codes = problem.starter_code
    requested_language = request.POST.get('language', request.GET.get('language', 'python'))
    language = requested_language if requested_language in supported_languages else 'python'
    source_code = request.POST.get('source_code', starter_codes.get(language, ''))
    public_test_cases = (
        problem.public_test_cases[:5]
        if _valid_public_test_cases(problem.public_test_cases)
        else []
    )
    history = CodingProblemSubmission.objects.filter(user=request.user, problem=problem)[:10]
    bookmark = CodingProblemBookmark.objects.filter(user=request.user, problem=problem).first()

    if request.method == 'POST' and request.POST.get('action') == 'bookmark':
        if bookmark:
            bookmark.delete()
            messages.success(request, 'Problem removed from bookmarks.')
        else:
            CodingProblemBookmark.objects.get_or_create(user=request.user, problem=problem)
            messages.success(request, 'Problem bookmarked.')
        return redirect('technical_problem', problem_slug=problem.slug)

    test_results = []
    if request.method == 'POST' and request.POST.get('action') == 'submit':
        if requested_language not in supported_languages:
            provider_error = 'Choose a supported language.'
        elif not source_code.strip() or len(source_code) > 12000:
            provider_error = 'Enter code no larger than 12,000 characters.'
        elif request.POST.get('send_to_provider') != 'on':
            provider_error = 'Confirm that your code and public inputs may be sent to the external execution provider.'
        elif not _allow_rate(request.user, 'arena', 6):
            provider_error = 'Submission limit reached. Wait a minute before trying again.'
        elif not public_test_cases:
            provider_error = 'This problem has no public test cases available for evaluation.'
        else:
            cases = public_test_cases
            passed = 0
            status = 'Provider error'
            failed_feedback = ''
            for index, case in enumerate(cases, start=1):
                try:
                    actual = compile_code(language, source_code, case['input'])
                except (CompilerConfigurationError, CompilerProviderError) as error:
                    provider_error = str(error)
                    failed_feedback = provider_error
                    break
                expected = str(case['expected']).strip()
                actual_text = str(actual['output']).strip()
                passed_case = actual['status'].casefold() == 'accepted' and actual_text == expected
                test_results.append({
                    'number': index,
                    'passed': passed_case,
                    'status': actual['status'],
                    'expected': expected,
                    'actual': actual_text,
                    'runtime': actual['time'],
                })
                if passed_case:
                    passed += 1
                elif status == 'Provider error':
                    status = actual['status'] if actual['status'].casefold() != 'accepted' else 'Wrong Answer'
                    failed_feedback = (
                        f'Public test {index} did not match. Compare output formatting and check edge cases.'
                        if status == 'Wrong Answer'
                        else actual_text
                    )
            if not provider_error:
                if passed == len(cases):
                    status = 'Accepted'
                    failed_feedback = 'All publicly shown test cases passed. No hidden tests are run.'
                submission_result = {
                    'status': status,
                    'passed': passed,
                    'total': len(cases),
                    'feedback': failed_feedback,
                    'test_results': test_results,
                }
                CodingProblemSubmission.objects.create(
                    user=request.user,
                    problem=problem,
                    language=language,
                    source_code=source_code,
                    status=status,
                    passed_count=passed,
                    total_count=len(cases),
                    feedback=failed_feedback,
                )

    return render(request, 'portal/technical_problem.html', {
        'problem': problem,
        'public_test_cases': public_test_cases,
        'language_choices': COURSES,
        'language': language,
        'source_code': source_code or starter_codes.get(language, ''),
        'submission_result': submission_result,
        'provider_error': provider_error,
        'compiler_configured': compiler_is_configured(),
        'history': history,
        'is_bookmarked': bookmark is not None,
    })


def _valid_public_test_cases(test_cases):
    return (
        isinstance(test_cases, list)
        and bool(test_cases)
        and len(test_cases) <= 5
        and all(
            isinstance(case, dict)
            and isinstance(case.get('input'), str)
            and len(case['input']) <= 2000
            and isinstance(case.get('expected'), str)
            and len(case['expected']) <= 2000
            for case in test_cases
        )
    )
