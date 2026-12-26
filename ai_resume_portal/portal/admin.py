from django.contrib import admin
from .models import (
    Profile, Resume, ExtractedSkill, Job, Application, SavedJob, ResumeAnalysis,
    AptitudeQuestion, TechnicalLessonProgress, TechnicalTeacherConversation,
    CodingProblem, CompanyPreparation, CompanyPreparationProgress, CoreQuestion,
    CoreSubject, CoreTopic, CoreTopicProgress, AppearancePreference,
)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'city', 'phone', 'created_at']
    search_fields = ['user__username', 'city']


@admin.register(AppearancePreference)
class AppearancePreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'theme', 'custom_color', 'updated_at']
    list_filter = ['theme']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['updated_at']

@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ['user', 'uploaded_at', 'ats_score']
    list_filter = ['uploaded_at']
    search_fields = ['user__username']

@admin.register(ExtractedSkill)
class ExtractedSkillAdmin(admin.ModelAdmin):
    list_display = ['skill_name', 'resume', 'confidence']
    search_fields = ['skill_name']

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'location', 'experience_level', 'posted_at', 'is_active']
    list_filter = ['experience_level', 'is_active', 'posted_at']
    search_fields = ['title', 'company', 'location']

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['user', 'job', 'status', 'match_score', 'applied_at']
    list_filter = ['status', 'applied_at']
    search_fields = ['user__username', 'job__title']

@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ['user', 'job', 'saved_at']
    search_fields = ['user__username', 'job__title']

@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(admin.ModelAdmin):
    list_display = ['resume', 'analyzed_at']
    search_fields = ['resume__user__username']


@admin.register(AptitudeQuestion)
class AptitudeQuestionAdmin(admin.ModelAdmin):
    list_display = ['prompt_preview', 'category', 'topic', 'difficulty', 'is_active']
    list_filter = ['category', 'topic', 'difficulty', 'is_active']
    search_fields = ['prompt', 'topic', 'explanation']
    list_editable = ['is_active']
    ordering = ['category', 'topic', 'id']

    @admin.display(description='Question')
    def prompt_preview(self, obj):
        return obj.prompt[:100]


@admin.register(TechnicalLessonProgress)
class TechnicalLessonProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'course_slug', 'lesson_slug', 'completed', 'quiz_attempts', 'updated_at']
    list_filter = ['course_slug', 'completed']
    search_fields = ['user__username', 'course_slug', 'lesson_slug']


@admin.register(TechnicalTeacherConversation)
class TechnicalTeacherConversationAdmin(admin.ModelAdmin):
    list_display = ['user', 'course_slug', 'topic', 'language', 'updated_at']
    list_filter = ['course_slug', 'language']
    search_fields = ['user__username', 'topic']
    readonly_fields = ['messages']


@admin.register(CodingProblem)
class CodingProblemAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'difficulty', 'is_active']
    list_filter = ['category', 'difficulty', 'is_active']
    search_fields = ['title', 'description']
    prepopulated_fields = {'slug': ['title']}


@admin.register(CoreSubject)
class CoreSubjectAdmin(admin.ModelAdmin):
    list_display = ['title', 'display_order', 'is_active']
    list_filter = ['is_active']
    search_fields = ['title', 'description']
    prepopulated_fields = {'slug': ['title']}


@admin.register(CoreTopic)
class CoreTopicAdmin(admin.ModelAdmin):
    list_display = ['title', 'subject', 'level', 'display_order', 'is_active']
    list_filter = ['subject', 'level', 'is_active']
    search_fields = ['title', 'explanation', 'revision_notes']
    prepopulated_fields = {'slug': ['title']}


@admin.register(CoreQuestion)
class CoreQuestionAdmin(admin.ModelAdmin):
    list_display = ['prompt_preview', 'topic', 'company', 'difficulty', 'source_label', 'is_active']
    list_filter = ['topic__subject', 'difficulty', 'company', 'is_active']
    search_fields = ['prompt', 'explanation']

    @admin.display(description='Question')
    def prompt_preview(self, obj):
        return obj.prompt[:100]


@admin.register(CompanyPreparation)
class CompanyPreparationAdmin(admin.ModelAdmin):
    list_display = ['name', 'display_order', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'overview']
    prepopulated_fields = {'slug': ['name']}


@admin.register(CoreTopicProgress)
class CoreTopicProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'topic', 'completed', 'updated_at']
    list_filter = ['completed', 'topic__subject']
    search_fields = ['user__username', 'topic__title']
    readonly_fields = ['user', 'topic', 'completed', 'updated_at']


@admin.register(CompanyPreparationProgress)
class CompanyPreparationProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'company', 'section_slug', 'completed', 'updated_at']
    list_filter = ['company', 'completed']
    search_fields = ['user__username', 'company__name', 'section_slug']
    readonly_fields = ['user', 'company', 'section_slug', 'completed', 'updated_at']
