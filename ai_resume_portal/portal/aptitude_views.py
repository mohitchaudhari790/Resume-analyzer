import random
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from .aptitude_forms import AptitudeStartForm
from .models import AptitudeAttempt, AptitudeAttemptQuestion, AptitudeQuestion


DEFAULT_TEST_QUESTION_COUNT = 20


def retrieve_questions(mode, category='', topic='', count=DEFAULT_TEST_QUESTION_COUNT):
    """Return a randomized, bounded set of active bank questions for a new attempt."""
    if mode == AptitudeAttempt.MODE_PRACTICE:
        candidates = list(
            AptitudeQuestion.objects.filter(
                is_active=True, category=category, topic=topic,
            ).values_list('id', flat=True)
        )
        selected_ids = random.sample(candidates, min(10, len(candidates)))
        questions_by_id = {
            question.pk: question
            for question in AptitudeQuestion.objects.filter(id__in=selected_ids)
        }
        return [questions_by_id[question_id] for question_id in selected_ids]

    chosen_ids = []
    count = max(1, int(count))
    targets = {
        AptitudeQuestion.CATEGORY_QUANTITATIVE: (count + 2) // 3,
        AptitudeQuestion.CATEGORY_LOGICAL: (count + 1) // 3,
        AptitudeQuestion.CATEGORY_VERBAL: count // 3,
    }
    categorized_ids = list(
        AptitudeQuestion.objects.filter(is_active=True).values_list('id', 'category')
    )
    ids_by_category = {}
    for question_id, category_key in categorized_ids:
        ids_by_category.setdefault(category_key, []).append(question_id)
    for category_key, target in targets.items():
        ids = ids_by_category.get(category_key, [])
        random.shuffle(ids)
        chosen_ids.extend(ids[:target])
    all_ids = [question_id for question_id, _ in categorized_ids]
    remaining = [question_id for question_id in all_ids if question_id not in chosen_ids]
    random.shuffle(remaining)
    chosen_ids.extend(remaining[:max(0, count - len(chosen_ids))])
    random.shuffle(chosen_ids)
    selected_ids = chosen_ids[:count]
    questions_by_id = {
        question.pk: question
        for question in AptitudeQuestion.objects.filter(id__in=selected_ids)
    }
    return [questions_by_id[question_id] for question_id in selected_ids]


def _topic_statistics(user):
    rows = AptitudeAttemptQuestion.objects.filter(
        attempt__user=user,
        attempt__status=AptitudeAttempt.STATUS_SUBMITTED,
        was_correct__isnull=False,
    ).values('category', 'topic').annotate(
        total=Count('id'),
        correct=Count('id', filter=Q(was_correct=True)),
    )
    statistics = []
    for row in rows:
        correct = row['correct'] or 0
        statistics.append({
            **row,
            'percent': round(correct * 100 / row['total']) if row['total'] else 0,
        })
    return sorted(statistics, key=lambda item: (item['percent'], item['total'], item['topic']))


def _finalize_attempt(attempt):
    """Score and finalize once, under a row lock; submitted attempts never change."""
    with transaction.atomic():
        locked = AptitudeAttempt.objects.select_for_update().get(pk=attempt.pk)
        if locked.status == AptitudeAttempt.STATUS_SUBMITTED:
            return locked
        correct_count = 0
        questions = list(locked.questions.all())
        for item in questions:
            item.was_correct = item.selected_option == item.correct_option
            if item.was_correct:
                correct_count += 1
            item.save(update_fields=['was_correct'])
        locked.correct_count = correct_count
        locked.question_count = len(questions)
        locked.score = round(correct_count * 100 / len(questions)) if questions else 0
        locked.status = AptitudeAttempt.STATUS_SUBMITTED
        locked.submitted_at = timezone.now()
        locked.save(update_fields=[
            'correct_count', 'question_count', 'score', 'status', 'submitted_at',
        ])
        return locked


def _expire_if_needed(attempt):
    if attempt.mode == AptitudeAttempt.MODE_TEST and attempt.is_expired:
        return _finalize_attempt(attempt)
    return attempt


def _start_question(attempt):
    unanswered = attempt.questions.filter(selected_option__isnull=True).order_by('order').first()
    return unanswered.order if unanswered else 1


@login_required
@never_cache
def aptitude_home(request):
    _expire_user_attempts(request.user)
    questions = AptitudeQuestion.objects.filter(is_active=True)
    category_topics = []
    for category, label in AptitudeQuestion.CATEGORY_CHOICES:
        topics = list(
            questions.filter(category=category).values_list('topic', flat=True).distinct().order_by('topic')
        )
        category_topics.append({
            'key': category,
            'label': label,
            'topics': topics,
            'question_count': questions.filter(category=category).count(),
        })
    attempts = AptitudeAttempt.objects.filter(user=request.user).order_by('-started_at')[:8]
    for attempt in attempts:
        if attempt.status == AptitudeAttempt.STATUS_IN_PROGRESS:
            attempt.continue_order = _start_question(attempt)
    return render(request, 'portal/aptitude_home.html', {
        'category_topics': category_topics,
        'attempts': attempts,
        'topic_statistics': _topic_statistics(request.user),
    })


def _expire_user_attempts(user):
    expired = AptitudeAttempt.objects.filter(
        user=user,
        mode=AptitudeAttempt.MODE_TEST,
        status=AptitudeAttempt.STATUS_IN_PROGRESS,
        expires_at__lte=timezone.now(),
    )
    for attempt in expired:
        _finalize_attempt(attempt)


@login_required
def aptitude_start(request):
    if request.method != 'POST':
        return redirect('aptitude_home')
    form = AptitudeStartForm(request.POST)
    if not form.is_valid():
        messages.error(request, '; '.join(
            str(error) for errors in form.errors.values() for error in errors
        ))
        return redirect('aptitude_home')

    mode = form.cleaned_data['mode']
    category = form.cleaned_data.get('category', '')
    topic = form.cleaned_data.get('topic', '')
    duration = form.cleaned_data['duration_minutes']
    requested_count = form.cleaned_data.get('question_count') or DEFAULT_TEST_QUESTION_COUNT
    selected_questions = retrieve_questions(mode, category, topic, requested_count)
    if not selected_questions:
        messages.error(request, 'There are no active questions available for that selection.')
        return redirect('aptitude_home')

    now = timezone.now()
    with transaction.atomic():
        attempt = AptitudeAttempt.objects.create(
            user=request.user,
            mode=mode,
            category=category,
            topic=topic,
            duration_minutes=duration,
            expires_at=now + timedelta(minutes=duration) if mode == AptitudeAttempt.MODE_TEST else None,
            question_count=len(selected_questions),
        )
        AptitudeAttemptQuestion.objects.bulk_create([
            AptitudeAttemptQuestion(
                attempt=attempt,
                question=question,
                order=order,
                prompt=question.prompt,
                options=question.options,
                correct_option=question.correct_option,
                explanation=question.explanation,
                category=question.category,
                topic=question.topic,
            )
            for order, question in enumerate(selected_questions, start=1)
        ])
    return redirect('aptitude_question', attempt_id=attempt.id, question_order=1)


@login_required
@never_cache
def aptitude_question(request, attempt_id, question_order):
    error = ''

    if request.method == 'POST':
        with transaction.atomic():
            attempt = get_object_or_404(
                AptitudeAttempt.objects.select_for_update(),
                pk=attempt_id,
                user=request.user,
            )
            attempt = _expire_if_needed(attempt)
            if attempt.status == AptitudeAttempt.STATUS_SUBMITTED:
                return redirect('aptitude_result', attempt_id=attempt.id)
            question = get_object_or_404(attempt.questions, order=question_order)
            action = request.POST.get('action')
            allowed_actions = {'save', 'previous', 'next', 'mark', 'finish'}
            if action not in allowed_actions:
                error = 'Choose a valid question action.'
            else:
                value = request.POST.get('selected_option')
                if value not in (None, ''):
                    try:
                        selected_option = int(value)
                    except (TypeError, ValueError):
                        selected_option = -1
                    if selected_option < 0 or selected_option >= len(question.options):
                        error = 'Choose one of the listed answer options.'
                    else:
                        question.selected_option = selected_option
                if not error:
                    if action == 'mark':
                        question.is_marked = not question.is_marked
                    question.save(update_fields=['selected_option', 'is_marked'])
                    if action == 'finish':
                        _finalize_attempt(attempt)
                        return redirect('aptitude_result', attempt_id=attempt.id)
                    if action == 'previous':
                        return redirect(
                            'aptitude_question',
                            attempt_id=attempt.id,
                            question_order=max(1, question.order - 1),
                        )
                    if action == 'next':
                        return redirect(
                            'aptitude_question',
                            attempt_id=attempt.id,
                            question_order=min(attempt.question_count, question.order + 1),
                        )
                    if action == 'save':
                        messages.success(request, 'Your answer has been saved.')
    else:
        attempt = get_object_or_404(AptitudeAttempt, pk=attempt_id, user=request.user)
        attempt = _expire_if_needed(attempt)
        if attempt.status == AptitudeAttempt.STATUS_SUBMITTED:
            return redirect('aptitude_result', attempt_id=attempt.id)
        question = get_object_or_404(attempt.questions, order=question_order)

    question.option_rows = [
        {'index': index, 'text': option, 'selected': index == question.selected_option}
        for index, option in enumerate(question.options)
    ]
    return render(request, 'portal/aptitude_question.html', {
        'attempt': attempt,
        'question': question,
        'error': error,
        'progress_percent': round(question.order * 100 / attempt.question_count),
        'remaining_seconds': max(0, int((attempt.expires_at - timezone.now()).total_seconds()))
        if attempt.expires_at else None,
    })


@login_required
@never_cache
def aptitude_result(request, attempt_id):
    attempt = get_object_or_404(AptitudeAttempt, pk=attempt_id, user=request.user)
    attempt = _expire_if_needed(attempt)
    if attempt.status != AptitudeAttempt.STATUS_SUBMITTED:
        return redirect(
            'aptitude_question',
            attempt_id=attempt.id,
            question_order=_start_question(attempt),
        )
    questions = list(attempt.questions.all())
    for question in questions:
        question.correct_text = question.options[question.correct_option]
        question.selected_text = (
            question.options[question.selected_option]
            if question.selected_option is not None and question.selected_option < len(question.options)
            else ''
        )
    topic_rows = {}
    for question in questions:
        row = topic_rows.setdefault(question.topic, {'topic': question.topic, 'total': 0, 'correct': 0})
        row['total'] += 1
        row['correct'] += int(bool(question.was_correct))
    topic_statistics = [
        {**row, 'percent': round(row['correct'] * 100 / row['total'])}
        for row in topic_rows.values()
    ]
    weakest = min(topic_statistics, key=lambda row: row['percent']) if topic_statistics else None
    completed_at = attempt.submitted_at
    if attempt.mode == AptitudeAttempt.MODE_TEST and attempt.expires_at:
        completed_at = min(completed_at, attempt.expires_at)
    time_taken_seconds = max(0, int((completed_at - attempt.started_at).total_seconds()))
    return render(request, 'portal/aptitude_result.html', {
        'attempt': attempt,
        'questions': questions,
        'topic_statistics': topic_statistics,
        'weakest_topic': weakest,
        'incorrect_count': attempt.question_count - attempt.correct_count,
        'accuracy': attempt.score,
        'time_taken_minutes': time_taken_seconds // 60,
        'time_taken_remainder': time_taken_seconds % 60,
    })


@login_required
@never_cache
def aptitude_history(request):
    _expire_user_attempts(request.user)
    attempts = AptitudeAttempt.objects.filter(user=request.user).order_by('-started_at')
    for attempt in attempts:
        if attempt.status == AptitudeAttempt.STATUS_IN_PROGRESS:
            attempt.continue_order = _start_question(attempt)
    return render(request, 'portal/aptitude_history.html', {'attempts': attempts})


@login_required
def aptitude_submit(request, attempt_id):
    if request.method != 'POST':
        return redirect('aptitude_home')
    attempt = get_object_or_404(AptitudeAttempt, pk=attempt_id, user=request.user)
    attempt = _expire_if_needed(attempt)
    if attempt.status != AptitudeAttempt.STATUS_SUBMITTED:
        _finalize_attempt(attempt)
    return redirect('aptitude_result', attempt_id=attempt.id)
