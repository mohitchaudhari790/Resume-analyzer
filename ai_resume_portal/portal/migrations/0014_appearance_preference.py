import django.core.validators
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('portal', '0013_normalize_part3_question_options'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AppearancePreference',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID',
                )),
                ('theme', models.CharField(
                    choices=[
                        ('emerald-luxury', 'Emerald Luxury'),
                        ('arctic-teal', 'Arctic Teal'),
                        ('champagne-gold', 'Champagne Gold'),
                        ('crimson-titanium', 'Crimson Titanium'),
                        ('midnight-blue', 'Midnight Blue'),
                        ('titanium-silver', 'Titanium Silver'),
                        ('pure-light', 'Pure Light'),
                        ('custom', 'Custom Color'),
                    ],
                    default='midnight-blue',
                    max_length=24,
                )),
                ('custom_color', models.CharField(
                    blank=True,
                    max_length=7,
                    validators=[django.core.validators.RegexValidator(
                        regex='^#[0-9A-Fa-f]{6}$',
                        message='Enter a six-digit HEX color such as #4F46E5.',
                    )],
                )),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='appearance_preference',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
        ),
    ]
