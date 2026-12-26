import random
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    CoreQuestion,
    TechnicalAssessmentAttempt,
    TechnicalAssessmentQuestion,
)


def question_bank(scope_type, scope):
    questions = CoreQuestion.objects.filter(is_active=True)
    if scope_type == 'topic':
        return questions.filter(topic=scope, company__isnull=True)
    if scope_type == 'subject':
        return questions.filter(topic__subject=scope, company__isnull=True)
    if scope_type == 'company':
        return questions.filter(Q(company=scope) | Q(company__isnull=True)).distinct()
    raise ValueError('Unsupported assessment scope.')


def available_question_counts(questions):
    return {
        count: questions.count()
        for count in (10, 20, 30)
    }


@transaction.atomic
def create_attempt(user, scope_type, scope, question_count, difficulty, timed, duration_minutes):
    questions = question_bank(scope_type, scope)
    if difficulty != 'all':
        questions = questions.filter(difficulty=difficulty)
    candidates = list(questions)
    if len(candidates) < question_count:
        raise ValueError('Not enough active questions are available for this selection.')
    selected = random.sample(candidates, question_count)
    now = timezone.now()
    duration_seconds = duration_minutes * 60 if timed else None
    fields = {
        'user': user,
        'question_count': question_count,
        'timed': timed,
        'duration_seconds': duration_seconds,
        'expires_at': now + timedelta(seconds=duration_seconds) if timed else None,
    }
    if scope_type == 'subject':
        fields['subject'] = scope
    elif scope_type == 'topic':
        fields['topic'] = scope
    else:
        fields['company'] = scope
    attempt = TechnicalAssessmentAttempt.objects.create(**fields)
    snapshots = []
    for order, question in enumerate(selected, start=1):
        options = list(question.options)
        correct_answer = options[question.correct_option]
        random.shuffle(options)
        snapshots.append(TechnicalAssessmentQuestion(
            attempt=attempt,
            question=question,
            order=order,
            prompt=question.prompt,
            options=options,
            correct_option=options.index(correct_answer),
            explanation=question.explanation,
            topic_title=question.topic.title,
            difficulty=question.difficulty,
        ))
    TechnicalAssessmentQuestion.objects.bulk_create(snapshots)
    return attempt


def finish_attempt(attempt, expired=False):
    if attempt.status != 'in_progress':
        return attempt
    answers = list(attempt.questions.all())
    correct_count = 0
    for answer in answers:
        answer.was_correct = answer.selected_option == answer.correct_option
        correct_count += int(answer.was_correct)
        answer.save(update_fields=['was_correct'])
    attempt.correct_count = correct_count
    attempt.score_percent = round(correct_count * 100 / attempt.question_count)
    attempt.status = 'expired' if expired else 'submitted'
    attempt.completed_at = timezone.now()
    attempt.save(update_fields=['correct_count', 'score_percent', 'status', 'completed_at'])
    return attempt


def seconds_remaining(attempt):
    if not attempt.timed or attempt.expires_at is None:
        return None
    return max(0, int((attempt.expires_at - timezone.now()).total_seconds()))
