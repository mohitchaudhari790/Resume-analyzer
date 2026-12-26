from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0004_mock_interview_models'),
    ]

    operations = [
        migrations.AddField(
            model_name='mockinterviewsession',
            name='difficulty',
            field=models.CharField(
                choices=[
                    ('beginner', 'Beginner'),
                    ('intermediate', 'Intermediate'),
                    ('advanced', 'Advanced'),
                ],
                default='intermediate',
                max_length=12,
            ),
        ),
    ]
