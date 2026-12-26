from django import forms


class TechnicalAssessmentSetupForm(forms.Form):
    question_count = forms.TypedChoiceField(
        choices=(),
        coerce=int,
        label='Number of questions',
    )
    difficulty = forms.ChoiceField(
        choices=[
            ('all', 'All difficulty levels'),
            ('easy', 'Easy'),
            ('medium', 'Medium'),
            ('hard', 'Hard'),
        ],
        initial='all',
    )
    timed = forms.BooleanField(required=False, initial=True)
    duration_minutes = forms.TypedChoiceField(
        choices=[(10, '10 minutes'), (20, '20 minutes'), (30, '30 minutes')],
        coerce=int,
        required=False,
        initial=20,
        label='Time limit',
    )

    def __init__(self, *args, available_counts=None, **kwargs):
        super().__init__(*args, **kwargs)
        available_counts = available_counts or {}
        self.fields['question_count'].choices = [
            (count, f'{count} questions')
            for count in (10, 20, 30)
            if available_counts.get(count, 0) >= count
        ]

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('timed') and not cleaned_data.get('duration_minutes'):
            self.add_error('duration_minutes', 'Choose a duration for a timed test.')
        if not cleaned_data.get('timed'):
            cleaned_data['duration_minutes'] = None
        return cleaned_data
