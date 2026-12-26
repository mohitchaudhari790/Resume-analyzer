from django.urls import path
from . import appearance_views, aptitude_views, technical_part3_views, technical_views, views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    
    path('upload-resume/', views.upload_resume, name='upload_resume'),
    path('analyze-resume/<int:resume_id>/', views.analyze_resume, name='analyze_resume'),
    path('saved-resumes/', views.saved_resumes, name='saved_resumes'),
    path('delete-resume/<int:resume_id>/', views.delete_resume, name='delete_resume'),
    
    path('jobs/', views.job_listings, name='job_listings'),
    path('jobs/<int:job_id>/', views.job_detail, name='job_detail'),
    path('jobs/<int:job_id>/apply/', views.apply_job, name='apply_job'),
    path('jobs/<int:job_id>/save/', views.save_job, name='save_job'),
    path('jobs/<int:job_id>/unsave/', views.unsave_job, name='unsave_job'),
    path('add-job/', views.add_job, name='add_job'),
    path('recommended-jobs/', views.recommended_jobs, name='recommended_jobs'),
    
    path('ai-job-match/', views.ai_job_match, name='ai_job_match'),
    path('saved-jobs/', views.saved_jobs, name='saved_jobs'),
    path('application-tracker/', views.application_tracker, name='application_tracker'),
    path('profile-settings/', views.profile_settings, name='profile_settings'),
    path('appearance-settings/', appearance_views.appearance_settings, name='appearance_settings'),

    path('mock-interviews/', views.mock_interview_history, name='mock_interview_history'),
    path('mock-interviews/start/', views.mock_interview_setup, name='mock_interview_setup'),
    path(
        'mock-interviews/<int:session_id>/question/<int:question_number>/',
        views.mock_interview_question,
        name='mock_interview_question',
    ),
    path(
        'mock-interviews/<int:session_id>/finish/',
        views.mock_interview_finish,
        name='mock_interview_finish',
    ),
    path(
        'mock-interviews/<int:session_id>/report/',
        views.mock_interview_report,
        name='mock_interview_report',
    ),

    path('aptitude/', aptitude_views.aptitude_home, name='aptitude_home'),
    path('aptitude/start/', aptitude_views.aptitude_start, name='aptitude_start'),
    path(
        'aptitude/attempt/<int:attempt_id>/question/<int:question_order>/',
        aptitude_views.aptitude_question,
        name='aptitude_question',
    ),
    path(
        'aptitude/attempt/<int:attempt_id>/submit/',
        aptitude_views.aptitude_submit,
        name='aptitude_submit',
    ),
    path(
        'aptitude/attempt/<int:attempt_id>/result/',
        aptitude_views.aptitude_result,
        name='aptitude_result',
    ),
    path('aptitude/history/', aptitude_views.aptitude_history, name='aptitude_history'),

    path('technical/', technical_views.technical_dashboard, name='technical_dashboard'),
    path('technical/courses/<slug:course_slug>/', technical_views.technical_course, name='technical_course'),
    path(
        'technical/courses/<slug:course_slug>/lessons/<slug:lesson_slug>/',
        technical_views.technical_lesson,
        name='technical_lesson',
    ),
    path('technical/teacher/', technical_views.technical_teacher, name='technical_teacher'),
    path(
        'technical/teacher/<int:conversation_id>/',
        technical_views.technical_teacher,
        name='technical_teacher_conversation',
    ),
    path('technical/compiler/', technical_views.technical_compiler, name='technical_compiler'),
    path('technical/conversations/', technical_views.technical_conversations, name='technical_conversations'),
    path('technical/voice/', technical_views.technical_voice, name='technical_voice'),
    path('technical/voice/transcribe/', technical_views.technical_voice_transcribe, name='technical_voice_transcribe'),
    path('technical/voice/speak/', technical_views.technical_voice_speak, name='technical_voice_speak'),
    path('technical/arena/', technical_views.technical_arena, name='technical_arena'),
    path('technical/arena/<slug:problem_slug>/', technical_views.technical_problem, name='technical_problem'),
    path('technical/core-cs/', technical_part3_views.technical_core_cs, name='technical_core_cs'),
    path('technical/core-cs/<slug:subject_slug>/', technical_part3_views.technical_subject, name='technical_subject'),
    path('technical/core-cs/topic/<slug:topic_slug>/', technical_part3_views.technical_topic, name='technical_topic'),
    path('technical/companies/', technical_part3_views.company_preparation_list, name='company_preparation_list'),
    path('technical/companies/<slug:company_slug>/', technical_part3_views.company_preparation_detail, name='company_preparation_detail'),
    path(
        'technical/assessments/start/<str:scope_type>/<slug:scope_slug>/',
        technical_part3_views.technical_assessment_start,
        name='technical_assessment_start',
    ),
    path('technical/assessments/', technical_part3_views.technical_assessments, name='technical_assessments'),
    path(
        'technical/assessments/<int:attempt_id>/question/<int:order>/',
        technical_part3_views.technical_assessment_question,
        name='technical_assessment_question',
    ),
    path(
        'technical/assessments/<int:attempt_id>/result/',
        technical_part3_views.technical_assessment_result,
        name='technical_assessment_result',
    ),
    path('technical/performance/', technical_part3_views.technical_performance, name='technical_performance'),
]
