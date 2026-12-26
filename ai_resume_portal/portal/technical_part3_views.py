from collections import defaultdict
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Case, Count, IntegerField, Sum, When
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from .models import (
    CodingProblemSubmission,
    CompanyPreparation,
    CompanyPreparationProgress,
    CoreQuestion,
    CoreSubject,
    CoreTopic,
    CoreTopicProgress,
    TechnicalAssessmentAttempt,
    TechnicalAssessmentQuestion,
    TechnicalCodeSubmission,
    TechnicalLessonProgress,
)
from .technical_assessment_services import (
    available_question_counts,
    create_attempt,
    finish_attempt,
    question_bank,
    seconds_remaining,
)
from .technical_curriculum import course_catalog
from .technical_part3_forms import TechnicalAssessmentSetupForm


def _topic_counts(user, subject):
    completed_ids = set(CoreTopicProgress.objects.filter(
        user=user,
        topic__subject=subject,
        completed=True,
    ).values_list('topic_id', flat=True))
    topics = list(subject.topics.filter(is_active=True))
    for topic in topics:
        topic.is_completed = topic.pk in completed_ids
        topic.question_count = CoreQuestion.objects.filter(
            topic=topic,
            company__isnull=True,
            is_active=True,
        ).count()
    return topics


@login_required
@never_cache
def technical_core_cs(request):
    subjects = list(CoreSubject.objects.filter(is_active=True).prefetch_related('topics'))
    for subject in subjects:
        topics = list(_topic_counts(request.user, subject))
        subject.active_topics = topics
        subject.completed_topics = sum(topic.is_completed for topic in topics)
        subject.topic_count = len(topics)
        subject.question_count = CoreQuestion.objects.filter(
            topic__subject=subject,
            company__isnull=True,
            is_active=True,
        ).count()
    return render(request, 'portal/technical_core_cs.html', {'subjects': subjects})


@login_required
@never_cache
def technical_subject(request, subject_slug):
    subject = get_object_or_404(CoreSubject, slug=subject_slug, is_active=True)
    topics = _topic_counts(request.user, subject)
    return render(request, 'portal/technical_subject.html', {
        'subject': subject,
        'topics': topics,
        'question_count': CoreQuestion.objects.filter(
            topic__subject=subject,
            company__isnull=True,
            is_active=True,
        ).count(),
    })


@login_required
@never_cache
def technical_topic(request, topic_slug):
    topic = get_object_or_404(
        CoreTopic.objects.select_related('subject'),
        slug=topic_slug,
        is_active=True,
        subject__is_active=True,
    )
    questions = list(CoreQuestion.objects.filter(
        topic=topic,
        company__isnull=True,
        is_active=True,
    ))
    for question in questions:
        question.correct_text = question.options[question.correct_option]
    feedback = None
    feedback_question_id = None
    answer_index = None
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'complete':
            CoreTopicProgress.objects.update_or_create(
                user=request.user,
                topic=topic,
                defaults={'completed': True},
            )
            messages.success(request, 'Topic marked complete in your learning progress.')
            return redirect('technical_topic', topic_slug=topic.slug)
        if action == 'practice':
            try:
                question_id = int(request.POST.get('question_id', ''))
                answer_index = int(request.POST.get('answer', ''))
            except (TypeError, ValueError):
                question_id = answer_index = -1
            question = next((item for item in questions if item.pk == question_id), None)
            if question is None or answer_index not in range(4):
                feedback = 'Select one of the four listed options.'
            else:
                feedback_question_id = question.pk
                feedback = 'Correct.' if answer_index == question.correct_option else 'Not quite.'
        else:
            feedback = 'Choose a valid topic action.'
    progress = CoreTopicProgress.objects.filter(user=request.user, topic=topic).first()
    return render(request, 'portal/technical_topic.html', {
        'topic': topic,
        'questions': questions,
        'progress': progress,
        'feedback': feedback,
        'feedback_question_id': feedback_question_id,
        'answer_index': answer_index,
        'available_counts': available_question_counts(question_bank('topic', topic)),
    })


@login_required
@never_cache
def company_preparation_list(request):
    companies = list(CompanyPreparation.objects.filter(is_active=True))
    for company in companies:
        sections = company.roadmap if isinstance(company.roadmap, list) else []
        section_slugs = [
            section['slug']
            for section in sections
            if isinstance(section, dict) and section.get('slug')
        ]
        completed = CompanyPreparationProgress.objects.filter(
            user=request.user,
            company=company,
            completed=True,
            section_slug__in=section_slugs,
        ).count() if section_slugs else 0
        company.section_count = len(sections)
        company.completed_sections = completed
        company.progress_percent = round(100 * completed / len(sections)) if sections else 0
    return render(request, 'portal/technical_companies.html', {'companies': companies})


@login_required
@never_cache
def company_preparation_detail(request, company_slug):
    company = get_object_or_404(CompanyPreparation, slug=company_slug, is_active=True)
    roadmap = company.roadmap if isinstance(company.roadmap, list) else []
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'progress':
            section_slug = request.POST.get('section_slug', '')
            section = next(
                (item for item in roadmap if isinstance(item, dict) and item.get('slug') == section_slug),
                None,
            )
            if section is None:
                raise Http404('Preparation section not found.')
            completed = request.POST.get('completed') == 'on'
            CompanyPreparationProgress.objects.update_or_create(
                user=request.user,
                company=company,
                section_slug=section_slug,
                defaults={'completed': completed},
            )
            messages.success(request, 'Company preparation progress updated.')
            return redirect('company_preparation_detail', company_slug=company.slug)
        if action == 'practice':
            question = get_object_or_404(
                CoreQuestion,
                pk=request.POST.get('question_id'),
                company=company,
                is_active=True,
            )
            question.correct_text = question.options[question.correct_option]
            try:
                selected_option = int(request.POST.get('answer', ''))
            except (TypeError, ValueError):
                selected_option = -1
            if selected_option not in range(4):
                practice_feedback = (question.pk, 'Select one of the four listed options.', False)
            else:
                correct = selected_option == question.correct_option
                practice_feedback = (
                    question.pk,
                    'Correct.' if correct else 'Not quite.',
                    correct,
                )
            return render(request, 'portal/technical_company_detail.html', {
                **_company_detail_context(request.user, company, roadmap),
                'practice_feedback': practice_feedback,
            })
        raise Http404('Invalid company preparation action.')
    return render(request, 'portal/technical_company_detail.html', _company_detail_context(
        request.user,
        company,
        roadmap,
    ))


def _company_detail_context(user, company, roadmap):
    progress = {
        row.section_slug: row.completed
        for row in CompanyPreparationProgress.objects.filter(user=user, company=company)
    }
    sections = []
    for section in roadmap:
        if isinstance(section, dict) and section.get('slug') and section.get('title'):
            sections.append({**section, 'completed': progress.get(section['slug'], False)})
    practice_questions = list(
        CoreQuestion.objects.filter(company=company, is_active=True)
        .select_related('topic', 'topic__subject')[:10]
    )
    for question in practice_questions:
        question.topic_title = question.topic.title
    return {
        'company': company,
        'sections': sections,
        'completed_sections': sum(section['completed'] for section in sections),
        'practice_questions': practice_questions,
        'available_counts': available_question_counts(question_bank('company', company)),
    }


def _assessment_scope(scope_type, scope_slug):
    if scope_type == 'subject':
        return get_object_or_404(CoreSubject, slug=scope_slug, is_active=True)
    if scope_type == 'topic':
        return get_object_or_404(CoreTopic, slug=scope_slug, is_active=True, subject__is_active=True)
    if scope_type == 'company':
        return get_object_or_404(CompanyPreparation, slug=scope_slug, is_active=True)
    raise Http404('Assessment scope not found.')


def _scope_title(scope_type, scope):
    return scope.name if scope_type == 'company' else scope.title


@login_required
@never_cache
def technical_assessment_start(request, scope_type, scope_slug):
    scope = _assessment_scope(scope_type, scope_slug)
    base_questions = question_bank(scope_type, scope)
    available_counts = available_question_counts(base_questions)
    form = TechnicalAssessmentSetupForm(
        request.POST or None,
        available_counts=available_counts,
    )
    if request.method == 'POST' and form.is_valid():
        try:
            attempt = create_attempt(
                request.user,
                scope_type,
                scope,
                form.cleaned_data['question_count'],
                form.cleaned_data['difficulty'],
                form.cleaned_data['timed'],
                form.cleaned_data['duration_minutes'],
            )
        except ValueError as error:
            form.add_error(None, str(error))
        else:
            return redirect('technical_assessment_question', attempt_id=attempt.pk, order=1)
    available_for_difficulty = {
        difficulty: base_questions.filter(difficulty=difficulty).count()
        for difficulty in ('easy', 'medium', 'hard')
    }
    return render(request, 'portal/technical_assessment_start.html', {
        'scope_type': scope_type,
        'scope': scope,
        'scope_title': _scope_title(scope_type, scope),
        'form': form,
        'available_counts': available_counts,
        'available_for_difficulty': available_for_difficulty,
    })


@login_required
@never_cache
def technical_assessments(request):
    attempts = TechnicalAssessmentAttempt.objects.filter(user=request.user).select_related(
        'subject', 'topic', 'company',
    )[:30]
    subjects = CoreSubject.objects.filter(is_active=True)
    companies = CompanyPreparation.objects.filter(is_active=True)
    return render(request, 'portal/technical_assessments.html', {
        'attempts': attempts,
        'subjects': subjects,
        'companies': companies,
    })


def _save_assessment_answer(request, answer):
    selected_raw = request.POST.get('selected_option', '')
    if selected_raw == '':
        selected = None
    else:
        try:
            selected = int(selected_raw)
        except (TypeError, ValueError):
            return 'Choose a valid answer option.'
        if selected not in range(4):
            return 'Choose one of the four listed answer options.'
    answer.selected_option = selected
    answer.marked_for_review = request.POST.get('marked_for_review') == 'on'
    answer.save(update_fields=['selected_option', 'marked_for_review'])
    return None


@login_required
@never_cache
def technical_assessment_question(request, attempt_id, order):
    attempt = get_object_or_404(
        TechnicalAssessmentAttempt.objects.select_related('subject', 'topic', 'company'),
        pk=attempt_id,
        user=request.user,
    )
    if attempt.status != 'in_progress':
        return redirect('technical_assessment_result', attempt_id=attempt.pk)
    if attempt.timed and attempt.expires_at and timezone.now() >= attempt.expires_at:
        finish_attempt(attempt, expired=True)
        return redirect('technical_assessment_result', attempt_id=attempt.pk)
    answer = get_object_or_404(TechnicalAssessmentQuestion, attempt=attempt, order=order)
    error = None
    if request.method == 'POST':
        if attempt.timed and attempt.expires_at and timezone.now() >= attempt.expires_at:
            finish_attempt(attempt, expired=True)
            return redirect('technical_assessment_result', attempt_id=attempt.pk)
        action = request.POST.get('action')
        target_order = None
        if action and action.startswith('jump:'):
            try:
                target_order = int(action.partition(':')[2])
            except ValueError:
                target_order = 0
            action = 'jump'
        if action not in {'finish', 'next', 'previous', 'save', 'jump'}:
            error = 'Choose a valid assessment action.'
        elif action == 'jump' and target_order not in range(1, attempt.question_count + 1):
            error = 'Choose a valid assessment question.'
        else:
            error = _save_assessment_answer(request, answer)
        if error is None:
            if action == 'finish':
                finish_attempt(attempt)
                return redirect('technical_assessment_result', attempt_id=attempt.pk)
            if action == 'jump':
                return redirect(
                    'technical_assessment_question',
                    attempt_id=attempt.pk,
                    order=target_order,
                )
            if action == 'next':
                return redirect(
                    'technical_assessment_question',
                    attempt_id=attempt.pk,
                    order=min(attempt.question_count, order + 1),
                )
            if action == 'previous':
                return redirect(
                    'technical_assessment_question',
                    attempt_id=attempt.pk,
                    order=max(1, order - 1),
                )
            if action == 'save':
                return redirect(
                    'technical_assessment_question',
                    attempt_id=attempt.pk,
                    order=order,
                )
            if action not in {'jump'}:
                error = 'Choose a valid assessment action.'
    answer.refresh_from_db()
    navigation = list(attempt.questions.values('order', 'selected_option', 'marked_for_review'))
    return render(request, 'portal/technical_assessment_question.html', {
        'attempt': attempt,
        'answer': answer,
        'navigation': navigation,
        'seconds_remaining': seconds_remaining(attempt),
        'error': error,
    })


@login_required
@never_cache
def technical_assessment_result(request, attempt_id):
    attempt = get_object_or_404(
        TechnicalAssessmentAttempt.objects.select_related('subject', 'topic', 'company'),
        pk=attempt_id,
        user=request.user,
    )
    if attempt.status == 'in_progress':
        if attempt.timed and attempt.expires_at and timezone.now() >= attempt.expires_at:
            finish_attempt(attempt, expired=True)
        else:
            return redirect(
                'technical_assessment_question',
                attempt_id=attempt.pk,
                order=1,
            )
    questions = list(attempt.questions.all())
    topic_results = defaultdict(lambda: {'correct': 0, 'total': 0})
    for answer in questions:
        result = topic_results[answer.topic_title]
        result['total'] += 1
        result['correct'] += int(bool(answer.was_correct))
        answer.correct_text = answer.options[answer.correct_option]
        answer.selected_text = (
            answer.options[answer.selected_option]
            if answer.selected_option is not None
            else None
        )
    for title, result in topic_results.items():
        result['title'] = title
        result['accuracy'] = round(100 * result['correct'] / result['total'])
    return render(request, 'portal/technical_assessment_result.html', {
        'attempt': attempt,
        'questions': questions,
        'topic_results': list(topic_results.values()),
    })


def _add_activity(activity_counts, timestamp):
    if timestamp:
        activity_counts[timezone.localtime(timestamp).date()] += 1


@login_required
@never_cache
def technical_performance(request):
    user = request.user
    courses = course_catalog({
        (row.course_slug, row.lesson_slug): row.completed
        for row in TechnicalLessonProgress.objects.filter(user=user)
    })
    total_lessons = sum(course['lesson_count'] for course in courses)
    completed_lessons = sum(course['completed_count'] for course in courses)
    problem_submissions = CodingProblemSubmission.objects.filter(user=user)
    code_submissions = TechnicalCodeSubmission.objects.filter(user=user)
    attempts = TechnicalAssessmentAttempt.objects.filter(
        user=user,
        status__in=['submitted', 'expired'],
    )
    assessment_count = attempts.count()
    recent_attempts = list(attempts.select_related(
        'subject', 'topic', 'company',
    ).order_by('-completed_at')[:10])
    subject_scores = attempts.filter(
        subject__isnull=False,
        score_percent__isnull=False,
    ).values(
        'subject__title',
    ).annotate(
        attempts=Count('pk'),
        average=Avg('score_percent'),
    ).order_by('subject__title')
    topic_scores = TechnicalAssessmentQuestion.objects.filter(
        attempt__user=user,
        attempt__status__in=['submitted', 'expired'],
        was_correct__isnull=False,
    ).values('topic_title').annotate(
        total=Count('pk'),
        correct=Sum(Case(
            When(was_correct=True, then=1),
            default=0,
            output_field=IntegerField(),
        )),
    )
    subject_performance = [
        {
            'title': item['subject__title'],
            'attempts': item['attempts'],
            'average': round(item['average']),
        }
        for item in subject_scores
    ]
    topic_performance = []
    for stats in topic_scores:
        accuracy = round(100 * stats['correct'] / stats['total'])
        topic_performance.append({
            'title': stats['topic_title'],
            'correct': stats['correct'],
            'total': stats['total'],
            'accuracy': accuracy,
        })
    topic_performance.sort(key=lambda result: (result['accuracy'], result['title']))
    weak_topics = [result for result in topic_performance if result['accuracy'] < 60][:4]
    strong_topics = [result for result in reversed(topic_performance) if result['accuracy'] >= 80][:4]
    recommendations = weak_topics[:3]

    companies = list(CompanyPreparation.objects.filter(is_active=True))
    company_progress = []
    for company in companies:
        sections = company.roadmap if isinstance(company.roadmap, list) else []
        section_slugs = [
            section['slug']
            for section in sections
            if isinstance(section, dict) and section.get('slug')
        ]
        section_count = len(section_slugs)
        completed_count = CompanyPreparationProgress.objects.filter(
            user=user,
            company=company,
            completed=True,
            section_slug__in=section_slugs,
        ).count() if section_slugs else 0
        company_progress.append({
            'company': company,
            'total': section_count,
            'completed': completed_count,
            'percent': round(100 * completed_count / section_count) if section_count else 0,
        })

    today = timezone.localdate()
    start_date = today - timedelta(days=6)
    activity_counts = defaultdict(int)
    for timestamp in TechnicalLessonProgress.objects.filter(
        user=user,
        updated_at__date__range=(start_date, today),
    ).values_list('updated_at', flat=True):
        _add_activity(activity_counts, timestamp)
    for timestamp in problem_submissions.filter(
        created_at__date__range=(start_date, today),
    ).values_list('created_at', flat=True):
        _add_activity(activity_counts, timestamp)
    for timestamp in code_submissions.filter(
        created_at__date__range=(start_date, today),
    ).values_list('created_at', flat=True):
        _add_activity(activity_counts, timestamp)
    for timestamp in TechnicalAssessmentAttempt.objects.filter(
        user=user,
        completed_at__date__range=(start_date, today),
    ).values_list('completed_at', flat=True):
        _add_activity(activity_counts, timestamp)
    weekly_activity = []
    for offset in range(7):
        activity_date = start_date + timedelta(days=offset)
        weekly_activity.append({
            'date': activity_date,
            'label': activity_date.strftime('%a'),
            'count': activity_counts[activity_date],
        })
    max_activity = max((item['count'] for item in weekly_activity), default=0)
    for item in weekly_activity:
        item['percent'] = round(item['count'] * 100 / max_activity) if max_activity else 0

    history = []
    for submission in problem_submissions.select_related('problem')[:10]:
        history.append({
            'created_at': submission.created_at,
            'kind': 'Coding problem',
            'title': submission.problem.title,
            'status': f'{submission.status} · {submission.passed_count}/{submission.total_count} public tests',
        })
    for submission in code_submissions[:10]:
        history.append({
            'created_at': submission.created_at,
            'kind': 'Compiler run',
            'title': submission.language.upper(),
            'status': submission.status,
        })
    for attempt in recent_attempts:
        history.append({
            'created_at': attempt.completed_at,
            'kind': 'Assessment',
            'title': attempt.scope_title,
            'status': f'{attempt.score_percent}% · {attempt.correct_count}/{attempt.question_count}',
        })
    history.sort(key=lambda item: item['created_at'], reverse=True)

    return render(request, 'portal/technical_performance.html', {
        'courses': courses,
        'total_lessons': total_lessons,
        'completed_lessons': completed_lessons,
        'problem_attempts': problem_submissions.count(),
        'solved_problems': problem_submissions.filter(status='Accepted').values('problem_id').distinct().count(),
        'code_submission_count': code_submissions.count(),
        'assessment_count': assessment_count,
        'subject_performance': subject_performance,
        'topic_performance': topic_performance,
        'weak_topics': weak_topics,
        'strong_topics': strong_topics,
        'recommendations': recommendations,
        'company_progress': company_progress,
        'weekly_activity': weekly_activity,
        'history': history[:15],
    })
