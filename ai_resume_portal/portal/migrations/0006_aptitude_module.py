import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


QUESTIONS = [
    # Quantitative aptitude (10)
    ('quantitative', 'Percentages', 'What is 15% of 240?', ['24', '30', '36', '40'], 2, '10% of 240 is 24 and 5% is 12; together, 15% is 36.'),
    ('quantitative', 'Percentages', 'A jacket costs $800 and its price rises by 10%. What is the new price?', ['$820', '$840', '$880', '$900'], 2, '10% of $800 is $80. Adding that increase gives $880.'),
    ('quantitative', 'Ratios', 'The ratio of red to blue marbles is 3:5. If there are 64 marbles, how many are red?', ['20', '24', '40', '48'], 1, 'There are 8 equal parts, so each part is 64 ÷ 8 = 8. Red marbles are 3 × 8 = 24.'),
    ('quantitative', 'Work rates', 'Six workers complete a job in 8 days. At the same rate, how many days would 12 workers take?', ['3', '4', '6', '16'], 1, 'The work is 6 × 8 = 48 worker-days. With 12 workers, 48 ÷ 12 = 4 days.'),
    ('quantitative', 'Averages', 'What is the average of 12, 18, 21, and 29?', ['18', '20', '21', '22'], 1, 'Their sum is 80. Dividing by the 4 values gives an average of 20.'),
    ('quantitative', 'Simple interest', 'What simple interest accrues on $5,000 at 6% per year for 2 years?', ['$300', '$500', '$600', '$6,000'], 2, 'Simple interest is principal × rate × time: 5,000 × 0.06 × 2 = $600.'),
    ('quantitative', 'Speed and distance', 'A car travels 150 km in 2.5 hours. What is its average speed?', ['50 km/h', '60 km/h', '65 km/h', '75 km/h'], 1, 'Average speed is distance ÷ time: 150 ÷ 2.5 = 60 km/h.'),
    ('quantitative', 'Fractions', 'What is 3/4 of 2/5?', ['3/20', '5/9', '3/10', '6/9'], 2, 'Multiply numerators and denominators: (3 × 2)/(4 × 5) = 6/20 = 3/10.'),
    ('quantitative', 'Algebra', 'If 2x + 7 = 25, what is x?', ['7', '9', '11', '16'], 1, 'Subtract 7 to get 2x = 18, then divide by 2: x = 9.'),
    ('quantitative', 'Geometry', 'A circle has radius 7 cm. Using π = 22/7, what is its area?', ['44 cm²', '77 cm²', '154 cm²', '308 cm²'], 2, 'Area = πr² = (22/7) × 7² = 154 cm².'),
    # Logical reasoning (10)
    ('logical', 'Number series', 'What number comes next: 2, 6, 12, 20, 30, ...?', ['36', '40', '42', '44'], 2, 'The successive differences are 4, 6, 8, and 10; the next difference is 12, giving 42.'),
    ('logical', 'Number series', 'What number comes next: 1, 4, 9, 16, ...?', ['20', '24', '25', '36'], 2, 'These are consecutive squares: 1², 2², 3², 4². The next is 5² = 25.'),
    ('logical', 'Directions', 'A person faces north, turns right, turns right again, then turns left. Which direction are they facing?', ['North', 'South', 'East', 'West'], 2, 'North → east → south → east, so the final direction is east.'),
    ('logical', 'Ordering', 'P is to the left of Q, R is to the right of Q, and S is to the left of P. Who is second from the left?', ['S', 'P', 'Q', 'R'], 1, 'The order from left to right is S, P, Q, R; therefore P is second.'),
    ('logical', 'Deduction', 'All roses are flowers. Some flowers fade quickly. Which conclusion must be true?', ['All roses fade quickly.', 'Some roses fade quickly.', 'No roses fade quickly.', 'No definite conclusion about roses fading follows.'], 3, 'The flowers that fade may or may not include roses, so none of the first three claims is guaranteed.'),
    ('logical', 'Deduction', 'All squares are rectangles. No rectangle is a circle. Which statement follows?', ['Some squares are circles.', 'No square is a circle.', 'All circles are squares.', 'Some rectangles are not squares.'], 1, 'Squares are a subset of rectangles, and rectangles do not overlap with circles; therefore squares are not circles.'),
    ('logical', 'Letter series', 'What letter comes next: C, F, J, O, ...?', ['T', 'U', 'V', 'W'], 1, 'The positions increase by 3, 4, then 5. Add 6 to O (position 15) to get U (position 21).'),
    ('logical', 'Coding patterns', 'In a code, each letter is replaced by the next letter in the alphabet (CAT → DBU). How is DOG written?', ['EPH', 'EOG', 'FPH', 'DNG'], 0, 'Move each letter forward by one: D→E, O→P, and G→H, giving EPH.'),
    ('logical', 'Analogies', 'Book is to reading as fork is to ...', ['Writing', 'Eating', 'Cooking', 'Drawing'], 1, 'A book is used for reading; a fork is commonly used for eating.'),
    ('logical', 'Ordering', 'Mia is older than Noah, and Noah is older than Omar. Who is the youngest?', ['Mia', 'Noah', 'Omar', 'Cannot be determined'], 2, 'The stated order is Mia > Noah > Omar by age, so Omar is youngest.'),
    # Verbal ability (10)
    ('verbal', 'Subject-verb agreement', 'Choose the grammatically correct sentence.', ['Each of the applicants have submitted a résumé.', 'Each of the applicants has submitted a résumé.', 'Each of the applicant have submitted a résumé.', 'Each applicants has submitted a résumé.'], 1, '“Each” is singular, so it takes the singular verb “has.”'),
    ('verbal', 'Verb forms', 'She has _____ the report already.', ['write', 'wrote', 'written', 'writing'], 2, 'The present perfect uses has/have plus the past participle; the past participle of “write” is “written.”'),
    ('verbal', 'Vocabulary', 'Which word is closest in meaning to “concise”?', ['Brief', 'Unclear', 'Lengthy', 'Unrelated'], 0, '“Concise” means expressed clearly in few words; “brief” is the closest option.'),
    ('verbal', 'Vocabulary', 'Which word is the opposite of “scarce”?', ['Rare', 'Limited', 'Abundant', 'Insufficient'], 2, '“Scarce” means in short supply; “abundant” means plentiful.'),
    ('verbal', 'Plural forms', 'What is the standard plural form of “criterion”?', ['Criterions', 'Criteria', 'Criterias', 'Criterion'], 1, '“Criterion” is singular; its standard plural is “criteria.”'),
    ('verbal', 'Word usage', 'The company revised _____ travel policy last month.', ['it’s', 'its', 'their’s', 'its’'], 1, '“Its” is the possessive form. “It’s” means “it is” or “it has.”'),
    ('verbal', 'Word usage', 'The unexpected delay may _____ the product launch date.', ['effect', 'affect', 'effects', 'affecting'], 1, '“Affect” is the verb meaning to influence; “effect” is most often a noun.'),
    ('verbal', 'Reading comprehension', 'Read: “The team replaced two weekly status meetings with written updates. They recorded decisions in a shared log and saved about two meeting-hours per person each week.” What was one reported benefit?', ['Fewer recorded decisions', 'About two meeting-hours saved per person weekly', 'More weekly status meetings', 'A shorter project timeline was guaranteed'], 1, 'The passage explicitly reports saving about two meeting-hours per person each week.'),
    ('verbal', 'Reading comprehension', 'In the passage about written updates, where were decisions recorded?', ['In private email', 'In a shared log', 'In meeting minutes only', 'They were not recorded'], 1, 'The passage states that decisions were recorded in a shared log.'),
    ('verbal', 'Sentence clarity', 'Choose the clearest and grammatically correct sentence.', ['After reviewing the data, the analyst presented her findings.', 'After reviewing the data, her findings were presented by the analyst.', 'The analyst, reviewing data, her findings presented.', 'After the data reviewed, the analyst presenting findings.'], 0, 'The introductory phrase clearly modifies “the analyst,” the person who reviewed the data and presented the findings.'),
]


def seed_questions(apps, schema_editor):
    Question = apps.get_model('portal', 'AptitudeQuestion')
    for category, topic, prompt, options, correct_option, explanation in QUESTIONS:
        Question.objects.get_or_create(
            prompt=prompt,
            defaults={
                'category': category,
                'topic': topic,
                'options': options,
                'correct_option': correct_option,
                'explanation': explanation,
                'difficulty': 'intermediate',
                'is_active': True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0005_mockinterviewsession_difficulty'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AptitudeQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('category', models.CharField(choices=[('quantitative', 'Quantitative aptitude'), ('logical', 'Logical reasoning'), ('verbal', 'Verbal ability')], max_length=20)),
                ('topic', models.CharField(max_length=80)),
                ('prompt', models.TextField()),
                ('options', models.JSONField()),
                ('correct_option', models.PositiveSmallIntegerField()),
                ('explanation', models.TextField()),
                ('difficulty', models.CharField(default='intermediate', max_length=20)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'ordering': ['category', 'topic', 'id']},
        ),
        migrations.CreateModel(
            name='AptitudeAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('mode', models.CharField(choices=[('practice', 'Topic practice'), ('test', 'Timed test')], max_length=12)),
                ('category', models.CharField(blank=True, choices=[('quantitative', 'Quantitative aptitude'), ('logical', 'Logical reasoning'), ('verbal', 'Verbal ability')], max_length=20)),
                ('topic', models.CharField(blank=True, max_length=80)),
                ('duration_minutes', models.PositiveSmallIntegerField(choices=[(10, '10 minutes'), (20, '20 minutes'), (30, '30 minutes')])),
                ('status', models.CharField(choices=[('in_progress', 'In progress'), ('submitted', 'Submitted')], default='in_progress', max_length=12)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField(blank=True, null=True)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('score', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('correct_count', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('question_count', models.PositiveSmallIntegerField(default=0)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='aptitude_attempts', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-started_at']},
        ),
        migrations.CreateModel(
            name='AptitudeAttemptQuestion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order', models.PositiveSmallIntegerField()),
                ('prompt', models.TextField()),
                ('options', models.JSONField()),
                ('correct_option', models.PositiveSmallIntegerField()),
                ('explanation', models.TextField()),
                ('category', models.CharField(choices=[('quantitative', 'Quantitative aptitude'), ('logical', 'Logical reasoning'), ('verbal', 'Verbal ability')], max_length=20)),
                ('topic', models.CharField(max_length=80)),
                ('selected_option', models.PositiveSmallIntegerField(blank=True, null=True)),
                ('is_marked', models.BooleanField(default=False)),
                ('was_correct', models.BooleanField(blank=True, null=True)),
                ('attempt', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='questions', to='portal.aptitudeattempt')),
                ('question', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='attempts', to='portal.aptitudequestion')),
            ],
            options={
                'ordering': ['order'],
                'constraints': [
                    models.UniqueConstraint(fields=('attempt', 'order'), name='unique_aptitude_attempt_question_order'),
                    models.UniqueConstraint(fields=('attempt', 'question'), name='unique_aptitude_question_per_attempt'),
                ],
            },
        ),
        migrations.AddIndex(
            model_name='aptitudequestion',
            index=models.Index(fields=['category', 'topic', 'is_active'], name='portal_apt_cat_topic_active'),
        ),
        migrations.RunPython(seed_questions, migrations.RunPython.noop),
    ]
