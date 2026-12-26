# Generated for the mock interview module.
import django.conf
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0003_jobcategory_alter_resume_file_job_category'),
        migrations.swappable_dependency(django.conf.settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='MockInterviewSession',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('target_role', models.CharField(max_length=120)),
                ('experience_level', models.CharField(
                    choices=[
                        ('any', 'Any experience level'),
                        ('entry', 'Entry level'),
                        ('mid', 'Mid level'),
                        ('senior', 'Senior level'),
                    ],
                    default='any',
                    max_length=10,
                )),
                ('skill_context', models.JSONField(blank=True, default=list)),
                ('question_count', models.PositiveSmallIntegerField(
                    default=10,
                    validators=[
                        django.core.validators.MinValueValidator(1),
                        django.core.validators.MaxValueValidator(20),
                    ],
                )),
                ('status', models.CharField(
                    choices=[('in_progress', 'In progress'), ('completed', 'Completed')],
                    default='in_progress',
                    max_length=20,
                )),
                ('score', models.PositiveSmallIntegerField(
                    blank=True,
                    null=True,
                    validators=[django.core.validators.MaxValueValidator(100)],
                )),
                ('evaluator', models.CharField(default='Rule-based rubric', max_length=100)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='mock_interviews',
                    to=django.conf.settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='MockInterviewQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order', models.PositiveSmallIntegerField()),
                ('text', models.TextField()),
                ('category', models.CharField(blank=True, max_length=60)),
                ('skill', models.CharField(blank=True, max_length=100)),
                ('difficulty', models.CharField(blank=True, max_length=30)),
                ('session', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='questions',
                    to='portal.mockinterviewsession',
                )),
            ],
            options={
                'ordering': ['order'],
                'constraints': [
                    models.UniqueConstraint(
                        fields=('session', 'order'),
                        name='unique_mock_interview_question_order',
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name='MockInterviewAnswer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.TextField(blank=True)),
                ('score', models.PositiveSmallIntegerField(
                    blank=True,
                    null=True,
                    validators=[django.core.validators.MaxValueValidator(100)],
                )),
                ('feedback', models.TextField(blank=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('question', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='answer',
                    to='portal.mockinterviewquestion',
                )),
            ],
        ),
    ]
