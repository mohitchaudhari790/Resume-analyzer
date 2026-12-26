from django.db import migrations


def normalize_options(apps, schema_editor):
    Question = apps.get_model('portal', 'CoreQuestion')
    for question in Question.objects.all().iterator():
        if isinstance(question.options, str):
            options = question.options.split('|')
            if len(options) == 4:
                question.options = options
                question.save(update_fields=['options'])


def reverse_normalization(apps, schema_editor):
    # Keep normalized JSON arrays when reversing; converting them back would
    # reintroduce malformed question data used by the Part 3 learning pages.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ('portal', '0012_expand_core_cs_assessment_banks'),
    ]

    operations = [
        migrations.RunPython(normalize_options, reverse_normalization),
    ]
