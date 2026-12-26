from django.db import migrations


def add_grammar_question(apps, schema_editor):
    Question = apps.get_model('portal', 'AptitudeQuestion')
    Question.objects.get_or_create(
        prompt='Select the grammatically correct sentence: “Neither the manager nor the assistants ___ available.”',
        defaults={
            'category': 'verbal',
            'topic': 'Grammar',
            'options': [
                'Neither the manager nor the assistants was available.',
                'Neither the manager nor the assistants were available.',
                'Neither the manager or the assistants were available.',
                'Neither the manager nor the assistants is available yesterday.',
            ],
            'correct_option': 1,
            'explanation': 'With “neither … nor,” the verb agrees with the nearer subject. “Assistants” is plural, so “were” is correct.',
            'difficulty': 'intermediate',
            'is_active': True,
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ('portal', '0007_aptitude_topic_coverage'),
    ]

    operations = [
        migrations.RunPython(add_grammar_question, migrations.RunPython.noop),
    ]
