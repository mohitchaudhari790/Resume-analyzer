from django import forms

from .models import AptitudeAttempt, AptitudeQuestion


class AptitudeStartForm(forms.Form):
    mode = forms.ChoiceField(choices=AptitudeAttempt.MODE_CHOICES)
    question_count = forms.TypedChoiceField(
        choices=[(10, '10 questions'), (20, '20 questions'), (30, '30 questions')],
        coerce=int,
        initial=20,
        required=False,
        empty_value=20,
    )
    category = forms.ChoiceField(
        choices=[('', 'Choose a category')] + AptitudeQuestion.CATEGORY_CHOICES,
        required=False,
    )
    topic = forms.CharField(max_length=80, required=False)
    duration_minutes = forms.TypedChoiceField(
        choices=AptitudeAttempt.DURATION_CHOICES,
        coerce=int,
        initial=20,
    )

    def clean(self):
        cleaned_data = super().clean()
        mode = cleaned_data.get('mode')
        category = cleaned_data.get('category')
        topic = cleaned_data.get('topic', '').strip()
        if mode == AptitudeAttempt.MODE_PRACTICE:
            if not category or not topic:
                raise forms.ValidationError('Choose a category and topic for practice.')
            if not AptitudeQuestion.objects.filter(
                category=category, topic=topic, is_active=True,
            ).exists():
                raise forms.ValidationError('That topic is not currently available.')
            cleaned_data['topic'] = topic
        elif mode == AptitudeAttempt.MODE_TEST:
            cleaned_data['category'] = ''
            cleaned_data['topic'] = ''
        return cleaned_data
