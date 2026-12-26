from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from datetime import datetime


APPEARANCE_THEME_CHOICES = [
    ('emerald-luxury', 'Emerald Luxury'),
    ('arctic-teal', 'Arctic Teal'),
    ('champagne-gold', 'Champagne Gold'),
    ('crimson-titanium', 'Crimson Titanium'),
    ('midnight-blue', 'Midnight Blue'),
    ('titanium-silver', 'Titanium Silver'),
    ('pure-light', 'Pure Light'),
    ('custom', 'Custom Color'),
]
DEFAULT_APPEARANCE_THEME = 'midnight-blue'
HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r'^#[0-9A-Fa-f]{6}$',
    message='Enter a six-digit HEX color such as #4F46E5.',
)

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15, blank=True)
    city = models.CharField(max_length=100, blank=True)
    skills = models.TextField(blank=True)
    education = models.TextField(blank=True)
    experience = models.TextField(blank=True)
    linkedin = models.URLField(blank=True)
    portfolio = models.URLField(blank=True)
    profile_pic = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username

def resume_upload_path(instance, filename):
    """
    Generate upload path using original filename.
    If exists, append _YYYYMMDD
    """
    name, ext = filename.rsplit('.', 1)
    user_dir = f"resumes/{instance.user.id}/"
    base_path = f"{user_dir}{filename}"
    
    # Check if file exists
    import os
    from django.conf import settings
    full_path = os.path.join(settings.MEDIA_ROOT, base_path)
    
    counter = 1
    while os.path.exists(full_path):
        timestamp = datetime.now().strftime('%Y%m%d')
        new_filename = f"{name}_{timestamp}{counter}.{ext}"
        base_path = f"{user_dir}{new_filename}"
        full_path = os.path.join(settings.MEDIA_ROOT, base_path)
        counter += 1
    
    return base_path


class Resume(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to=resume_upload_path)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    parsed_text = models.TextField(blank=True)
    ats_score = models.IntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    def __str__(self):
        return f"{self.user.username} - {self.uploaded_at.strftime('%Y-%m-%d')}"

class ExtractedSkill(models.Model):
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='extracted_skills')
    skill_name = models.CharField(max_length=100)
    confidence = models.FloatField(default=1.0)
    
    def __str__(self):
        return self.skill_name

class JobCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = 'Job Categories'
    
    def __str__(self):
        return self.name


class Job(models.Model):
    EXPERIENCE_CHOICES = [
        ('entry', 'Entry Level (0-2 years)'),
        ('mid', 'Mid Level (2-5 years)'),
        ('senior', 'Senior Level (5+ years)'),
    ]
    
    JOB_TYPE_CHOICES = [
        ('full_time', 'Full-time'),
        ('part_time', 'Part-time'),
        ('internship', 'Internship'),
        ('contract', 'Contract'),
        ('remote', 'Remote'),
    ]
    
    title = models.CharField(max_length=200)
    category = models.ForeignKey(JobCategory, on_delete=models.SET_NULL, null=True, blank=True)
    company = models.CharField(max_length=200)
    company_website = models.URLField(blank=True, null=True)
    company_description = models.TextField(blank=True, null=True)
    industry = models.CharField(max_length=100, blank=True, null=True)
    location = models.CharField(max_length=100)
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES, default='full_time')
    salary_min = models.IntegerField(blank=True, null=True)
    salary_max = models.IntegerField(blank=True, null=True)
    required_skills = models.TextField()
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_CHOICES, default='entry')
    description = models.TextField()
    deadline = models.DateField()
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE)
    posted_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.title} at {self.company}"
    
    def get_posted_time(self):
        """Return human-readable posted time"""
        from django.utils import timezone
        from datetime import timedelta
        
        now = timezone.now()
        diff = now - self.posted_at
        
        if diff < timedelta(hours=1):
            return "Posted just now"
        elif diff < timedelta(days=1):
            hours = int(diff.total_seconds() / 3600)
            return f"Posted {hours} hour{'s' if hours > 1 else ''} ago"
        elif diff < timedelta(days=7):
            days = diff.days
            return f"Posted {days} day{'s' if days > 1 else ''} ago"
        elif diff < timedelta(days=30):
            weeks = diff.days // 7
            return f"Posted {weeks} week{'s' if weeks > 1 else ''} ago"
        else:
            months = diff.days // 30
            return f"Posted {months} month{'s' if months > 1 else ''} ago"

class Application(models.Model):
    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('review', 'Under Review'),
        ('interview', 'Interview'),
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    resume = models.ForeignKey(Resume, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='applied')
    applied_at = models.DateTimeField(auto_now_add=True)
    match_score = models.IntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    
    class Meta:
        unique_together = ['user', 'job']
    
    def __str__(self):
        return f"{self.user.username} - {self.job.title}"

class SavedJob(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    saved_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'job']
    
    def __str__(self):
        return f"{self.user.username} saved {self.job.title}"

class ResumeAnalysis(models.Model):
    resume = models.OneToOneField(Resume, on_delete=models.CASCADE)
    detected_skills = models.TextField(blank=True)
    missing_skills = models.TextField(blank=True)
    grammar_suggestions = models.TextField(blank=True)
    keyword_suggestions = models.TextField(blank=True)
    analyzed_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Analysis for {self.resume.user.username}"


class MockInterviewSession(models.Model):
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_IN_PROGRESS, 'In progress'),
        (STATUS_COMPLETED, 'Completed'),
    ]
    EXPERIENCE_CHOICES = [
        ('any', 'Any experience level'),
        ('entry', 'Entry level'),
        ('mid', 'Mid level'),
        ('senior', 'Senior level'),
    ]
    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mock_interviews')
    target_role = models.CharField(max_length=120)
    difficulty = models.CharField(max_length=12, choices=DIFFICULTY_CHOICES, default='intermediate')
    experience_level = models.CharField(max_length=10, choices=EXPERIENCE_CHOICES, default='any')
    skill_context = models.JSONField(default=list, blank=True)
    question_count = models.PositiveSmallIntegerField(default=10, validators=[MinValueValidator(1), MaxValueValidator(20)])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_IN_PROGRESS)
    score = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    evaluator = models.CharField(max_length=100, default='Rule-based rubric')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.target_role} interview for {self.user.username}"


class MockInterviewQuestion(models.Model):
    session = models.ForeignKey(MockInterviewSession, on_delete=models.CASCADE, related_name='questions')
    order = models.PositiveSmallIntegerField()
    text = models.TextField()
    category = models.CharField(max_length=60, blank=True)
    skill = models.CharField(max_length=100, blank=True)
    difficulty = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['session', 'order'], name='unique_mock_interview_question_order'),
        ]

    def __str__(self):
        return f"Question {self.order} for interview {self.session_id}"


class MockInterviewAnswer(models.Model):
    question = models.OneToOneField(MockInterviewQuestion, on_delete=models.CASCADE, related_name='answer')
    text = models.TextField(blank=True)
    score = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MaxValueValidator(100)])
    feedback = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Answer for interview question {self.question_id}"


class AptitudeQuestion(models.Model):
    CATEGORY_QUANTITATIVE = 'quantitative'
    CATEGORY_LOGICAL = 'logical'
    CATEGORY_VERBAL = 'verbal'
    CATEGORY_CHOICES = [
        (CATEGORY_QUANTITATIVE, 'Quantitative aptitude'),
        (CATEGORY_LOGICAL, 'Logical reasoning'),
        (CATEGORY_VERBAL, 'Verbal ability'),
    ]

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    topic = models.CharField(max_length=80)
    prompt = models.TextField()
    options = models.JSONField()
    correct_option = models.PositiveSmallIntegerField()
    explanation = models.TextField()
    difficulty = models.CharField(max_length=20, default='intermediate')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'topic', 'id']
        indexes = [
            models.Index(
                fields=['category', 'topic', 'is_active'],
                name='portal_apt_cat_topic_active',
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError
        if not isinstance(self.options, list) or len(self.options) != 4:
            raise ValidationError({'options': 'Provide exactly four answer options.'})
        if self.correct_option < 0 or self.correct_option >= len(self.options):
            raise ValidationError({'correct_option': 'Choose an option that exists.'})

    def __str__(self):
        return f"{self.get_category_display()} · {self.topic}: {self.prompt[:70]}"


class AptitudeAttempt(models.Model):
    MODE_PRACTICE = 'practice'
    MODE_TEST = 'test'
    MODE_CHOICES = [
        (MODE_PRACTICE, 'Topic practice'),
        (MODE_TEST, 'Timed test'),
    ]
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_SUBMITTED = 'submitted'
    STATUS_CHOICES = [
        (STATUS_IN_PROGRESS, 'In progress'),
        (STATUS_SUBMITTED, 'Submitted'),
    ]
    DURATION_CHOICES = [(10, '10 minutes'), (20, '20 minutes'), (30, '30 minutes')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='aptitude_attempts')
    mode = models.CharField(max_length=12, choices=MODE_CHOICES)
    category = models.CharField(max_length=20, choices=AptitudeQuestion.CATEGORY_CHOICES, blank=True)
    topic = models.CharField(max_length=80, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(choices=DURATION_CHOICES)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    correct_count = models.PositiveSmallIntegerField(null=True, blank=True)
    question_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['-started_at']

    @property
    def is_expired(self):
        from django.utils import timezone
        return (
            self.status == self.STATUS_IN_PROGRESS
            and self.expires_at is not None
            and timezone.now() >= self.expires_at
        )

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if self.pk and type(self).objects.filter(pk=self.pk, status=self.STATUS_SUBMITTED).exists():
            raise ValidationError('Submitted aptitude attempts are immutable.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if self.status == self.STATUS_SUBMITTED:
            raise ValidationError('Submitted aptitude attempts cannot be deleted.')
        return super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} · {self.get_mode_display()} · {self.started_at:%Y-%m-%d}"


class AptitudeAttemptQuestion(models.Model):
    attempt = models.ForeignKey(AptitudeAttempt, on_delete=models.CASCADE, related_name='questions')
    question = models.ForeignKey(AptitudeQuestion, on_delete=models.PROTECT, related_name='attempts')
    order = models.PositiveSmallIntegerField()
    prompt = models.TextField()
    options = models.JSONField()
    correct_option = models.PositiveSmallIntegerField()
    explanation = models.TextField()
    category = models.CharField(max_length=20, choices=AptitudeQuestion.CATEGORY_CHOICES)
    topic = models.CharField(max_length=80)
    selected_option = models.PositiveSmallIntegerField(null=True, blank=True)
    is_marked = models.BooleanField(default=False)
    was_correct = models.BooleanField(null=True, blank=True)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['attempt', 'order'], name='unique_aptitude_attempt_question_order'),
            models.UniqueConstraint(fields=['attempt', 'question'], name='unique_aptitude_question_per_attempt'),
        ]

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if AptitudeAttempt.objects.filter(
            pk=self.attempt_id, status=AptitudeAttempt.STATUS_SUBMITTED,
        ).exists():
            raise ValidationError('Submitted aptitude answers are immutable.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if AptitudeAttempt.objects.filter(
            pk=self.attempt_id, status=AptitudeAttempt.STATUS_SUBMITTED,
        ).exists():
            raise ValidationError('Submitted aptitude answers are immutable.')
        return super().delete(*args, **kwargs)

    def __str__(self):
        return f"Question {self.order} in aptitude attempt {self.attempt_id}"


class TechnicalLessonProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='technical_lesson_progress')
    course_slug = models.SlugField(max_length=32)
    lesson_slug = models.SlugField(max_length=40)
    completed = models.BooleanField(default=False)
    quiz_attempts = models.PositiveSmallIntegerField(default=0)
    quiz_correct = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'course_slug', 'lesson_slug'],
                name='unique_technical_lesson_progress',
            ),
        ]

    def __str__(self):
        return f"{self.user.username} · {self.course_slug} · {self.lesson_slug}"


class TechnicalTeacherConversation(models.Model):
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('hinglish', 'Hinglish'),
        ('mr', 'Marathi'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='technical_teacher_conversations')
    course_slug = models.SlugField(max_length=32)
    topic = models.CharField(max_length=120, blank=True)
    language = models.CharField(max_length=12, choices=LANGUAGE_CHOICES, default='en')
    messages = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.user.username} · {self.course_slug} · {self.created_at:%Y-%m-%d}"


class TechnicalCodeSnippet(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='technical_code_snippets')
    title = models.CharField(max_length=120)
    language = models.CharField(max_length=20)
    source_code = models.TextField(max_length=12000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.user.username} · {self.title}"


class TechnicalCodeSubmission(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='technical_code_submissions')
    snippet = models.ForeignKey(
        TechnicalCodeSnippet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='submissions',
    )
    language = models.CharField(max_length=20)
    source_code = models.TextField(max_length=12000)
    status = models.CharField(max_length=120)
    output = models.TextField(max_length=12000, blank=True)
    runtime_seconds = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} · {self.language} · {self.status}"


class CodingProblem(models.Model):
    CATEGORY_CHOICES = [
        ('arrays', 'Arrays'),
        ('strings', 'Strings'),
        ('searching', 'Searching'),
        ('sorting', 'Sorting'),
        ('linked-lists', 'Linked Lists'),
        ('stacks', 'Stacks'),
        ('queues', 'Queues'),
        ('recursion', 'Recursion'),
        ('trees', 'Trees'),
        ('graphs', 'Graphs'),
        ('dynamic-programming', 'Dynamic Programming'),
    ]
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField(max_length=160)
    category = models.CharField(max_length=24, choices=CATEGORY_CHOICES)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES)
    description = models.TextField()
    sample_input = models.TextField(blank=True)
    sample_output = models.TextField(blank=True)
    public_test_cases = models.JSONField(default=list)
    starter_code = models.JSONField(default=dict, blank=True)
    hint = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['difficulty', 'title']

    def __str__(self):
        return self.title


class CodingProblemBookmark(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='coding_problem_bookmarks')
    problem = models.ForeignKey(CodingProblem, on_delete=models.CASCADE, related_name='bookmarks')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'problem'], name='unique_coding_problem_bookmark'),
        ]

    def __str__(self):
        return f"{self.user.username} · {self.problem.title}"


class CodingProblemSubmission(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='coding_problem_submissions')
    problem = models.ForeignKey(CodingProblem, on_delete=models.CASCADE, related_name='submissions')
    language = models.CharField(max_length=20)
    source_code = models.TextField(max_length=12000)
    status = models.CharField(max_length=120)
    passed_count = models.PositiveSmallIntegerField(default=0)
    total_count = models.PositiveSmallIntegerField(default=0)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} · {self.problem.title} · {self.status}"


class CoreSubject(models.Model):
    slug = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=120)
    description = models.TextField()
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'title']

    def __str__(self):
        return self.title


class CoreTopic(models.Model):
    LEVEL_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    subject = models.ForeignKey(CoreSubject, on_delete=models.CASCADE, related_name='topics')
    slug = models.SlugField(max_length=90, unique=True)
    title = models.CharField(max_length=160)
    level = models.CharField(max_length=16, choices=LEVEL_CHOICES, default='beginner')
    explanation = models.TextField()
    practical_example = models.TextField(blank=True)
    revision_notes = models.TextField(blank=True)
    interview_questions = models.JSONField(default=list, blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['subject__display_order', 'display_order', 'title']

    def __str__(self):
        return f'{self.subject.title} · {self.title}'


class CoreQuestion(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    topic = models.ForeignKey(CoreTopic, on_delete=models.PROTECT, related_name='questions')
    company = models.ForeignKey(
        'CompanyPreparation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='questions',
    )
    prompt = models.TextField()
    options = models.JSONField()
    correct_option = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(3)],
    )
    explanation = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    source_label = models.CharField(max_length=80, default='Practice question')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['topic__subject__display_order', 'topic__display_order', 'id']

    def clean(self):
        from django.core.exceptions import ValidationError
        if not isinstance(self.options, list) or len(self.options) != 4:
            raise ValidationError({'options': 'Provide exactly four answer options.'})
        if any(not isinstance(option, str) or not option.strip() for option in self.options):
            raise ValidationError({'options': 'Every answer option must be non-empty text.'})
        if len(set(self.options)) != 4:
            raise ValidationError({'options': 'Answer options must be distinct.'})

    def __str__(self):
        return self.prompt[:100]


class CompanyPreparation(models.Model):
    slug = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=100)
    overview = models.TextField()
    roadmap = models.JSONField(default=list, blank=True)
    aptitude_topics = models.JSONField(default=list, blank=True)
    interview_questions = models.JSONField(default=list, blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'name']

    def __str__(self):
        return self.name


class CoreTopicProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='core_topic_progress')
    topic = models.ForeignKey(CoreTopic, on_delete=models.CASCADE, related_name='student_progress')
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'topic'], name='unique_core_topic_progress'),
        ]

    def __str__(self):
        return f'{self.user.username} · {self.topic.title}'


class CompanyPreparationProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='company_preparation_progress')
    company = models.ForeignKey(
        CompanyPreparation,
        on_delete=models.CASCADE,
        related_name='student_progress',
    )
    section_slug = models.SlugField(max_length=80)
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'company', 'section_slug'],
                name='unique_company_preparation_progress',
            ),
        ]

    def __str__(self):
        return f'{self.user.username} · {self.company.name} · {self.section_slug}'


class TechnicalAssessmentAttempt(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In progress'),
        ('submitted', 'Submitted'),
        ('expired', 'Expired'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='technical_assessment_attempts')
    subject = models.ForeignKey(
        CoreSubject,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='assessment_attempts',
    )
    topic = models.ForeignKey(
        CoreTopic,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='assessment_attempts',
    )
    company = models.ForeignKey(
        CompanyPreparation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='assessment_attempts',
    )
    question_count = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(10), MaxValueValidator(30)],
    )
    timed = models.BooleanField(default=True)
    duration_seconds = models.PositiveSmallIntegerField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='in_progress')
    correct_count = models.PositiveSmallIntegerField(null=True, blank=True)
    score_percent = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(100)],
    )
    started_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(subject__isnull=False, topic__isnull=True, company__isnull=True)
                    | models.Q(subject__isnull=True, topic__isnull=False, company__isnull=True)
                    | models.Q(subject__isnull=True, topic__isnull=True, company__isnull=False)
                ),
                name='technical_assessment_single_scope',
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(timed=True, duration_seconds__isnull=False)
                    | models.Q(timed=False, duration_seconds__isnull=True)
                ),
                name='technical_assessment_timer_matches_mode',
            ),
        ]

    @property
    def scope_title(self):
        if self.topic_id:
            return self.topic.title
        if self.subject_id:
            return self.subject.title
        return self.company.name

    def __str__(self):
        return f'{self.user.username} · {self.scope_title} · {self.started_at:%Y-%m-%d}'


class TechnicalAssessmentQuestion(models.Model):
    attempt = models.ForeignKey(
        TechnicalAssessmentAttempt,
        on_delete=models.CASCADE,
        related_name='questions',
    )
    question = models.ForeignKey(CoreQuestion, on_delete=models.PROTECT, related_name='attempts')
    order = models.PositiveSmallIntegerField()
    prompt = models.TextField()
    options = models.JSONField()
    correct_option = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(3)],
    )
    explanation = models.TextField()
    topic_title = models.CharField(max_length=160)
    difficulty = models.CharField(max_length=10, choices=CoreQuestion.DIFFICULTY_CHOICES)
    selected_option = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(3)],
    )
    marked_for_review = models.BooleanField(default=False)
    was_correct = models.BooleanField(null=True, blank=True)

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(
                fields=['attempt', 'order'],
                name='unique_technical_assessment_order',
            ),
            models.UniqueConstraint(
                fields=['attempt', 'question'],
                name='unique_technical_assessment_question',
            ),
        ]

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if TechnicalAssessmentAttempt.objects.filter(
            pk=self.attempt_id,
        ).exclude(status='in_progress').exists():
            raise ValidationError('Completed assessment answers are immutable.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if TechnicalAssessmentAttempt.objects.filter(
            pk=self.attempt_id,
        ).exclude(status='in_progress').exists():
            raise ValidationError('Completed assessment answers are immutable.')
        return super().delete(*args, **kwargs)

    def __str__(self):
        return f'Question {self.order} · {self.attempt_id}'


class AppearancePreference(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='appearance_preference',
    )
    theme = models.CharField(
        max_length=24,
        choices=APPEARANCE_THEME_CHOICES,
        default=DEFAULT_APPEARANCE_THEME,
    )
    custom_color = models.CharField(
        max_length=7,
        blank=True,
        validators=[HEX_COLOR_VALIDATOR],
    )
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.theme == 'custom' and not self.custom_color:
            raise ValidationError({'custom_color': 'Choose a custom accent color.'})

    def __str__(self):
        return f'{self.user.username} · {self.get_theme_display()}'
