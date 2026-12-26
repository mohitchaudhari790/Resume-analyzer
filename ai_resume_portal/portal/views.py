from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.db import transaction
from django.db.models import Avg, Count, Q
from .models import (
    Profile, Resume, Job, Application, SavedJob, ResumeAnalysis, ExtractedSkill,
    MockInterviewSession, MockInterviewQuestion, MockInterviewAnswer, AptitudeAttempt,
)
from .forms import UserRegisterForm, ProfileForm, ResumeUploadForm, JobForm, AdvancedJobSearchForm
from .interview_forms import MockInterviewSetupForm, MockInterviewAnswerForm
from .interview_evaluator import EVALUATOR_NAME, evaluate_answer
from .interview_question_generator import InterviewQuestionGenerator
from .ai_utils import parse_resume, analyze_resume as ai_analyze_resume, calculate_job_match, get_job_recommendations, get_missing_skills_for_job, trending_skills
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
import json
import os

def get_profile_completion(user, profile):
    profile_fields = [
        (user.first_name, 'first name'),
        (user.last_name, 'last name'),
        (user.email, 'email address'),
        (profile.phone, 'phone number'),
        (profile.city, 'city'),
        (profile.skills, 'skills'),
        (profile.education, 'education'),
        (profile.experience, 'experience'),
        (profile.linkedin, 'LinkedIn profile'),
        (profile.portfolio, 'portfolio'),
    ]
    missing_fields = [label for value, label in profile_fields if not (value or '').strip()]
    completion = round((len(profile_fields) - len(missing_fields)) * 100 / len(profile_fields))
    return completion, missing_fields


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Profile.objects.create(user=user)
            username = form.cleaned_data.get('username')
            messages.success(request, f'Account created for {username}!')
            login(request, user)
            return redirect('dashboard')
    else:
        form = UserRegisterForm()
    return render(request, 'portal/register.html', {'form': form})

def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = AuthenticationForm()
    return render(request, 'portal/login.html', {'form': form})

@login_required
def user_logout(request):
    logout(request)
    return redirect('login')

@login_required
def dashboard(request):
    profile = Profile.objects.get_or_create(user=request.user)[0]
    resumes = Resume.objects.filter(user=request.user).order_by('-uploaded_at')[:5]
    applications = Application.objects.filter(user=request.user).order_by('-applied_at')[:5]
    all_applications = Application.objects.filter(user=request.user)
    saved_jobs = SavedJob.objects.filter(user=request.user).count()
    total_jobs = Job.objects.filter(is_active=True).count()
    total_resumes = Resume.objects.filter(user=request.user).count()
    latest_resume = resumes.first()
    mock_interview_count = MockInterviewSession.objects.filter(user=request.user).count()
    recent_mock_interviews = MockInterviewSession.objects.filter(
        user=request.user,
    ).order_by('-created_at')[:3]
    aptitude_attempts = AptitudeAttempt.objects.filter(user=request.user)
    aptitude_attempt_count = aptitude_attempts.count()
    aptitude_completed = aptitude_attempts.filter(status=AptitudeAttempt.STATUS_SUBMITTED)
    aptitude_completed_count = aptitude_completed.count()
    aptitude_average_score = aptitude_completed.aggregate(average=Avg('score'))['average']

    profile_completion, profile_missing_fields = get_profile_completion(request.user, profile)

    application_counts = {
        row['status']: row['count']
        for row in all_applications.values('status').annotate(count=Count('id'))
    }
    application_total = sum(application_counts.values())
    application_status_summary = [
        {
            'key': status,
            'label': label,
            'count': application_counts.get(status, 0),
            'percentage': round(application_counts.get(status, 0) * 100 / application_total) if application_total else 0,
        }
        for status, label in Application.STATUS_CHOICES
    ]

    recommendations = []
    if profile_missing_fields:
        recommendations.append({
            'icon': 'fa-user-edit',
            'title': 'Complete your profile',
            'detail': 'Add your ' + ', '.join(profile_missing_fields[:3]) +
                      (' and other missing details.' if len(profile_missing_fields) > 3 else '.'),
            'url_name': 'profile_settings',
            'url_args': [],
            'action': 'Update profile',
        })
    if latest_resume is None:
        recommendations.append({
            'icon': 'fa-file-upload',
            'title': 'Add a resume',
            'detail': 'Upload your resume to see its saved analysis and prepare it for job applications.',
            'url_name': 'upload_resume',
            'url_args': [],
            'action': 'Upload resume',
        })
    elif not latest_resume.ats_score:
        recommendations.append({
            'icon': 'fa-chart-line',
            'title': 'Review your resume analysis',
            'detail': 'Your latest resume does not have a saved ATS score yet.',
            'url_name': 'analyze_resume',
            'url_args': [latest_resume.id],
            'action': 'Analyze resume',
        })
    if not application_total:
        recommendations.append({
            'icon': 'fa-briefcase',
            'title': 'Explore current openings',
            'detail': 'Browse active job listings and track the roles you apply for.',
            'url_name': 'job_listings',
            'url_args': [],
            'action': 'Browse jobs',
        })
    else:
        recommendations.append({
            'icon': 'fa-list-check',
            'title': 'Keep your applications moving',
            'detail': 'Review the latest status of your submitted applications.',
            'url_name': 'application_tracker',
            'url_args': [],
            'action': 'View applications',
        })

    # Keep the existing analysis context available for the latest resume.
    advanced_analysis = None
    if latest_resume:
        advanced_analysis = ai_analyze_resume(latest_resume)

    # NEW: Trending skills
    all_jobs = Job.objects.filter(is_active=True)
    trending_skills_list = trending_skills(all_jobs) if all_jobs.exists() else []

    context = {
        'profile': profile,
        'resumes': resumes,
        'applications': applications,
        'saved_jobs_count': saved_jobs,
        'total_jobs': total_jobs,
        'total_resumes': total_resumes,
        'advanced_analysis': advanced_analysis,
        'latest_resume': latest_resume,
        'trending_skills': trending_skills_list,
        'latest_resume_skills': list(latest_resume.extracted_skills.values_list('skill_name', flat=True)) if latest_resume else [],
        'profile_completion': profile_completion,
        'profile_missing_fields': profile_missing_fields,
        'application_total': application_total,
        'application_counts': application_counts,
        'application_status_summary': application_status_summary,
        'interview_stage_count': application_counts.get('interview', 0),
        'mock_interview_count': mock_interview_count,
        'recent_mock_interviews': recent_mock_interviews,
        'aptitude_attempt_count': aptitude_attempt_count,
        'aptitude_completed_count': aptitude_completed_count,
        'aptitude_average_score': aptitude_average_score,
        'recommendations': recommendations,
    }
    return render(request, 'portal/dashboard.html', context)

@login_required
def upload_resume(request):
    if request.method == 'POST':
        form = ResumeUploadForm(request.POST, request.FILES)
        if form.is_valid():
            resume = form.save(commit=False)
            resume.user = request.user
            resume.save()
            
            parsed_data = parse_resume(resume.file.path)
            resume.parsed_text = parsed_data['text']
            resume.save()
            
            for skill in parsed_data['skills']:
                ExtractedSkill.objects.create(resume=resume, skill_name=skill)
            
            messages.success(request, 'Resume uploaded successfully!')
            return redirect('analyze_resume', resume_id=resume.id)
    else:
        form = ResumeUploadForm()
    return render(request, 'portal/upload_resume.html', {'form': form})

@login_required
def analyze_resume(request, resume_id):
    resume = get_object_or_404(Resume, id=resume_id, user=request.user)
    
    analysis, created = ResumeAnalysis.objects.get_or_create(resume=resume)
    if created or not analysis.detected_skills:
        analysis_data = ai_analyze_resume(resume)
        analysis.detected_skills = ', '.join(analysis_data['detected_skills'])
        analysis.missing_skills = ', '.join(analysis_data['missing_skills'])
        analysis.grammar_suggestions = '\n'.join(analysis_data['grammar_suggestions'])
        analysis.keyword_suggestions = ', '.join(analysis_data['keyword_suggestions'])
        resume.ats_score = analysis_data['ats_score']
        resume.save()
        analysis.save()
    
    # Get all active jobs for recommendations
    all_jobs = Job.objects.filter(is_active=True)
    job_recommendations = get_job_recommendations(resume, all_jobs)
    
    # Get top 10 recommendations
    top_recommendations = job_recommendations[:10]
    
    context = {
        'resume': resume,
        'analysis': analysis,
        'job_recommendations': top_recommendations,
        'total_jobs_analyzed': len(all_jobs),
    }
    return render(request, 'portal/analyze_resume.html', context)

@login_required
def job_listings(request):
    """Advanced job listings with search and filters"""
    form = AdvancedJobSearchForm(request.GET)
    jobs = Job.objects.filter(is_active=True).order_by('-posted_at')
    
    # Get user's resume skills for match calculation
    user_skills = []
    if Resume.objects.filter(user=request.user).exists():
        latest_resume = Resume.objects.filter(user=request.user).latest('uploaded_at')
        user_skills = [skill.skill_name.lower() for skill in latest_resume.extracted_skills.all()]
    
    if form.is_valid():
        # Search query (title, company, skills)
        query = form.cleaned_data.get('query')
        if query:
            jobs = jobs.filter(
                Q(title__icontains=query) | 
                Q(company__icontains=query) | 
                Q(required_skills__icontains=query) |
                Q(description__icontains=query)
            )
        
        # Location filter
        location = form.cleaned_data.get('location')
        if location:
            jobs = jobs.filter(location__icontains=location)
        
        # Job type filter
        job_types = form.cleaned_data.get('job_type')
        if job_types:
            jobs = jobs.filter(job_type__in=job_types)
        
        # Experience level filter
        experience_levels = form.cleaned_data.get('experience_level')
        if experience_levels:
            jobs = jobs.filter(experience_level__in=experience_levels)
        
        # Salary range filter
        salary_min = form.cleaned_data.get('salary_min')
        salary_max = form.cleaned_data.get('salary_max')
        if salary_min:
            jobs = jobs.filter(salary_max__gte=salary_min)
        if salary_max:
            jobs = jobs.filter(salary_min__lte=salary_max)
        
        # Skills filter
        skills_query = form.cleaned_data.get('skills')
        if skills_query:
            skills_list = [s.strip() for s in skills_query.split(',')]
            for skill in skills_list:
                jobs = jobs.filter(required_skills__icontains=skill)
    
    # Calculate match scores for each job
    jobs_with_match = []
    for job in jobs:
        match_score = 0
        matched_skills = []
        missing_skills = []
        
        if user_skills:
            job_skills = [s.strip().lower() for s in job.required_skills.split(',')]
            matched_skills = [s for s in user_skills if s in job_skills]
            missing_skills = [s for s in job_skills if s not in user_skills]
            
            if job_skills:
                match_score = int((len(matched_skills) / len(job_skills)) * 100)
        
        # Check if job is saved
        is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
        has_applied = Application.objects.filter(user=request.user, job=job).exists()
        
        jobs_with_match.append({
            'job': job,
            'match_score': match_score,
            'matched_skills': matched_skills[:5],  # Show top 5
            'missing_skills': missing_skills[:5],  # Show top 5
            'is_saved': is_saved,
            'has_applied': has_applied,
        })
    
    # Sort by match score if user has resume
    if user_skills:
        jobs_with_match.sort(key=lambda x: x['match_score'], reverse=True)
    
    context = {
        'jobs_with_match': jobs_with_match,
        'form': form,
        'total_jobs': len(jobs_with_match),
        'has_resume': bool(user_skills),
    }
    return render(request, 'portal/job_listings.html', context)

@login_required
def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
    has_applied = Application.objects.filter(user=request.user, job=job).exists()
    
    match_score = 0
    matched_skills = []
    missing_skills = []
    
    if Resume.objects.filter(user=request.user).exists():
        latest_resume = Resume.objects.filter(user=request.user).latest('uploaded_at')
        match_score = calculate_job_match(latest_resume, job)
        missing_skills = get_missing_skills_for_job(latest_resume, job)
        
        # Get matched skills
        resume_text = latest_resume.parsed_text.lower()
        from .ai_utils import COMMON_SKILLS
        resume_skills = set([skill for skill in COMMON_SKILLS if skill in resume_text])
        job_required_skills = set([skill.strip().lower() for skill in job.required_skills.split(',')])
        matched_skills = list(resume_skills.intersection(job_required_skills))
    
    context = {
        'job': job,
        'is_saved': is_saved,
        'has_applied': has_applied,
        'match_score': match_score,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
    }
    return render(request, 'portal/job_detail.html', context)

@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    
    if not Resume.objects.filter(user=request.user).exists():
        messages.error(request, 'Please upload a resume first!')
        return redirect('upload_resume')
    
    latest_resume = Resume.objects.filter(user=request.user).latest('uploaded_at')
    match_score = calculate_job_match(latest_resume, job)
    
    application, created = Application.objects.get_or_create(
        user=request.user,
        job=job,
        defaults={'resume': latest_resume, 'match_score': match_score}
    )
    
    if created:
        messages.success(request, f'Successfully applied to {job.title}!')
    else:
        messages.info(request, 'You have already applied to this job.')
    
    return redirect('job_detail', job_id=job_id)

@login_required
def ai_job_match(request):
    if not Resume.objects.filter(user=request.user).exists():
        messages.warning(request, 'Please upload a resume first to see job matches.')
        return redirect('upload_resume')
    
    latest_resume = Resume.objects.filter(user=request.user).latest('uploaded_at')
    jobs = Job.objects.filter(is_active=True)
    
    job_matches = []
    for job in jobs:
        match_score = calculate_job_match(latest_resume, job)
        if match_score > 30:
            job_matches.append({'job': job, 'match_score': match_score})
    
    job_matches.sort(key=lambda x: x['match_score'], reverse=True)
    
    context = {'job_matches': job_matches[:10], 'resume': latest_resume}
    return render(request, 'portal/ai_job_match.html', context)

@login_required
def saved_jobs(request):
    saved = SavedJob.objects.filter(user=request.user).select_related('job')
    context = {'saved_jobs': saved}
    return render(request, 'portal/saved_jobs.html', context)

@login_required
def save_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    SavedJob.objects.get_or_create(user=request.user, job=job)
    messages.success(request, 'Job saved successfully!')
    return redirect('job_detail', job_id=job_id)

@login_required
def unsave_job(request, job_id):
    SavedJob.objects.filter(user=request.user, job_id=job_id).delete()
    messages.success(request, 'Job removed from saved list.')
    return redirect('saved_jobs')

@login_required
def application_tracker(request):
    applications = Application.objects.filter(user=request.user).select_related('job').order_by('-applied_at')
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        applications = applications.filter(status=status_filter)
    
    context = {'applications': applications, 'status_filter': status_filter}
    return render(request, 'portal/application_tracker.html', context)

@login_required
def profile_settings(request):
    profile = Profile.objects.get_or_create(user=request.user)[0]
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            request.user.first_name = request.POST.get('first_name', '')
            request.user.last_name = request.POST.get('last_name', '')
            request.user.email = request.POST.get('email', '')
            request.user.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile_settings')
    else:
        form = ProfileForm(instance=profile)
    
    profile_completion, profile_missing_fields = get_profile_completion(request.user, profile)
    context = {
        'form': form,
        'profile': profile,
        'profile_completion': profile_completion,
        'profile_missing_fields': profile_missing_fields,
    }
    return render(request, 'portal/profile_settings.html', context)

@staff_member_required
def add_job(request):
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.posted_by = request.user
            job.save()
            messages.success(request, 'Job posted successfully!')
            return redirect('job_listings')
    else:
        form = JobForm()
    return render(request, 'portal/add_job.html', {'form': form})

@login_required
def recommended_jobs(request):
    """Show AI-recommended jobs based on user's resume"""
    if not Resume.objects.filter(user=request.user).exists():
        messages.warning(request, 'Please upload a resume to get personalized job recommendations.')
        return redirect('upload_resume')
    
    latest_resume = Resume.objects.filter(user=request.user).latest('uploaded_at')
    user_skills = [skill.skill_name.lower() for skill in latest_resume.extracted_skills.all()]
    
    if not user_skills:
        messages.warning(request, 'No skills detected in your resume. Please upload a better resume.')
        return redirect('upload_resume')
    
    # Get all active jobs
    all_jobs = Job.objects.filter(is_active=True)
    
    # Calculate match scores
    recommendations = []
    for job in all_jobs:
        job_skills = [s.strip().lower() for s in job.required_skills.split(',')]
        matched_skills = [s for s in user_skills if s in job_skills]
        missing_skills = [s for s in job_skills if s not in user_skills]
        
        if job_skills:
            match_score = int((len(matched_skills) / len(job_skills)) * 100)
        else:
            match_score = 0
        
        # Only recommend jobs with at least 30% match
        if match_score >= 30:
            is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
            has_applied = Application.objects.filter(user=request.user, job=job).exists()
            
            recommendations.append({
                'job': job,
                'match_score': match_score,
                'matched_skills': matched_skills,
                'missing_skills': missing_skills,
                'is_saved': is_saved,
                'has_applied': has_applied,
            })
    
    # Sort by match score
    recommendations.sort(key=lambda x: x['match_score'], reverse=True)
    
    context = {
        'recommendations': recommendations[:20],  # Top 20 recommendations
        'total_recommendations': len(recommendations),
    }
    return render(request, 'portal/recommended_jobs.html', context)

@login_required
def saved_resumes(request):
    resumes = Resume.objects.filter(user=request.user).prefetch_related('extracted_skills').order_by('-uploaded_at')
    context = {'resumes': resumes}
    return render(request, 'portal/saved_resumes.html', context)

@login_required
def delete_resume(request, resume_id):
    if request.method == 'POST':
        resume = get_object_or_404(Resume, id=resume_id, user=request.user)
        
        # Delete the file from storage
        if resume.file:
            if os.path.isfile(resume.file.path):
                os.remove(resume.file.path)
        
        # Delete the resume record
        resume.delete()
        
        return JsonResponse({'success': True})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})


@login_required
def mock_interview_history(request):
    sessions = list(
        MockInterviewSession.objects.filter(user=request.user).prefetch_related('questions__answer')
    )
    for session in sessions:
        questions = list(session.questions.all())
        session.answered_count = sum(
            1 for question in questions
            if getattr(question, 'answer', None) and question.answer.text.strip()
        )
        unanswered = next(
            (question for question in questions
             if not getattr(question, 'answer', None) or not question.answer.text.strip()),
            None,
        )
        session.continue_question = unanswered.order if unanswered else 1
    return render(request, 'portal/mock_interview_history.html', {'sessions': sessions})


@login_required
def mock_interview_setup(request):
    if request.method == 'POST':
        form = MockInterviewSetupForm(request.POST)
        if form.is_valid():
            latest_resume = Resume.objects.filter(user=request.user).order_by('-uploaded_at').first()
            resume_skills = list(
                latest_resume.extracted_skills.values_list('skill_name', flat=True)
            ) if latest_resume else []
            profile_skills = []
            try:
                profile = request.user.profile
                profile_skills = [skill.strip() for skill in profile.skills.split(',') if skill.strip()]
            except Profile.DoesNotExist:
                pass
            skills = list(dict.fromkeys(
                skill for skill in resume_skills + profile_skills + form.cleaned_data['skills']
                if skill
            ))
            with transaction.atomic():
                session = MockInterviewSession.objects.create(
                    user=request.user,
                    target_role=form.cleaned_data['target_role'],
                    difficulty=form.cleaned_data['difficulty'],
                    skill_context=skills,
                    question_count=form.cleaned_data['question_count'],
                    evaluator=EVALUATOR_NAME,
                )
                question_data = InterviewQuestionGenerator(
                    skills=skills,
                    job_role=session.target_role,
                ).generate_interview_questions(
                    session.question_count,
                    session.difficulty,
                )
                MockInterviewQuestion.objects.bulk_create([
                    MockInterviewQuestion(
                        session=session,
                        order=index,
                        text=item['question'],
                        category=item.get('category', ''),
                        skill=item.get('skill', ''),
                        difficulty=item.get('difficulty', ''),
                    )
                    for index, item in enumerate(question_data, start=1)
                ])
            return redirect(
                'mock_interview_question',
                session_id=session.id,
                question_number=1,
            )
    else:
        form = MockInterviewSetupForm()
    return render(request, 'portal/mock_interview_setup.html', {
        'form': form,
        'suggested_roles': MockInterviewSetupForm.SUGGESTED_ROLES,
    })


def _complete_mock_interview(session):
    """Score saved answers with the local rubric and mark the session complete."""
    scores = []
    for question in session.questions.all():
        answer = getattr(question, 'answer', None)
        if not answer or not answer.text.strip():
            continue
        result = evaluate_answer(question.text, answer.text, question.skill)
        answer.score = result['score']
        answer.feedback = json.dumps(result, ensure_ascii=False)
        answer.save(update_fields=['score', 'feedback', 'updated_at'])
        scores.append(result['score'])
    session.status = MockInterviewSession.STATUS_COMPLETED
    session.score = round(sum(scores) / len(scores)) if scores else None
    session.evaluator = EVALUATOR_NAME
    session.completed_at = timezone.now()
    session.save(update_fields=['status', 'score', 'evaluator', 'completed_at'])


@login_required
def mock_interview_question(request, session_id, question_number):
    session = get_object_or_404(
        MockInterviewSession,
        id=session_id,
        user=request.user,
    )
    if session.status == MockInterviewSession.STATUS_COMPLETED:
        return redirect('mock_interview_report', session_id=session.id)
    question = get_object_or_404(
        MockInterviewQuestion,
        session=session,
        order=question_number,
    )
    saved_answer = getattr(question, 'answer', None)
    form = MockInterviewAnswerForm(initial={
        'answer': saved_answer.text if saved_answer else '',
    })
    if request.method == 'POST':
        form = MockInterviewAnswerForm(request.POST)
        if form.is_valid():
            answer_text = form.cleaned_data['answer']
            action = request.POST.get('action')
            if action not in {'previous', 'next', 'finish', 'leave'}:
                form.add_error(None, 'Choose how you want to continue.')
                return render(request, 'portal/mock_interview_question.html', {
                    'session': session,
                    'question': question,
                    'form': form,
                    'answered_count': MockInterviewAnswer.objects.filter(
                        question__session=session,
                    ).exclude(text='').count(),
                    'previous_number': max(1, question.order - 1),
                    'next_number': min(session.question_count, question.order + 1),
                    'progress_percent': round(question.order * 100 / session.question_count),
                    'has_saved_answer': bool(saved_answer and saved_answer.text.strip()),
                })
            result = evaluate_answer(question.text, answer_text, question.skill) if answer_text.strip() else {
                'score': None,
            }
            MockInterviewAnswer.objects.update_or_create(
                question=question,
                defaults={
                    'text': answer_text,
                    'score': result['score'],
                    'feedback': json.dumps(result, ensure_ascii=False) if answer_text.strip() else '',
                },
            )
            if action == 'finish':
                _complete_mock_interview(session)
                return redirect('mock_interview_report', session_id=session.id)
            if action == 'leave':
                return redirect('mock_interview_history')
            if action == 'previous':
                next_number = max(1, question.order - 1)
            else:
                next_number = min(session.question_count, question.order + 1)
            return redirect(
                'mock_interview_question',
                session_id=session.id,
                question_number=next_number,
            )
    answered_count = MockInterviewAnswer.objects.filter(
        question__session=session,
    ).exclude(text='').count()
    return render(request, 'portal/mock_interview_question.html', {
        'session': session,
        'question': question,
        'form': form,
        'answered_count': answered_count,
        'previous_number': max(1, question.order - 1),
        'next_number': min(session.question_count, question.order + 1),
        'progress_percent': round(question.order * 100 / session.question_count),
        'has_saved_answer': bool(saved_answer and saved_answer.text.strip()),
    })


@login_required
@require_POST
def mock_interview_finish(request, session_id):
    session = get_object_or_404(
        MockInterviewSession,
        id=session_id,
        user=request.user,
    )
    if session.status != MockInterviewSession.STATUS_COMPLETED:
        _complete_mock_interview(session)
    return redirect('mock_interview_report', session_id=session.id)


@login_required
def mock_interview_report(request, session_id):
    session = get_object_or_404(
        MockInterviewSession,
        id=session_id,
        user=request.user,
    )
    if session.status != MockInterviewSession.STATUS_COMPLETED:
        first_question = session.questions.order_by('order').first()
        if first_question:
            return redirect(
                'mock_interview_question',
                session_id=session.id,
                question_number=first_question.order,
            )
        return redirect('mock_interview_history')
    questions = list(session.questions.select_related('answer').all())
    answered_count = sum(
        1 for question in questions
        if getattr(question, 'answer', None) and question.answer.text.strip()
    )
    strengths = []
    improvements = []
    missing_concepts = []
    for question in questions:
        answer = getattr(question, 'answer', None)
        if not answer or not answer.text.strip():
            question.evaluation = None
            continue
        try:
            question.evaluation = json.loads(answer.feedback)
        except (TypeError, ValueError):
            question.evaluation = {
                'components': {},
                'strengths': [],
                'missing_concepts': [],
                'improvements': [answer.feedback] if answer.feedback else [],
                'example_answer': '',
            }
        for strength in question.evaluation.get('strengths', []):
            if strength not in strengths:
                strengths.append(strength)
        for improvement in question.evaluation.get('improvements', []):
            if improvement not in improvements:
                improvements.append(improvement)
        for concept in question.evaluation.get('missing_concepts', []):
            if concept not in missing_concepts:
                missing_concepts.append(concept)
    return render(request, 'portal/mock_interview_report.html', {
        'session': session,
        'questions': questions,
        'answered_count': answered_count,
        'strengths': strengths,
        'improvements': improvements,
        'missing_concepts': missing_concepts,
    })
