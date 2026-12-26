from django import forms


class MockInterviewSetupForm(forms.Form):
    SUGGESTED_ROLES = [
        'Python Developer',
        'Java Developer',
        'Django Developer',
        'Full Stack Developer',
        'Data Analyst',
        'Machine Learning Engineer',
        'Backend Developer',
        'Frontend Developer',
        'Software Engineer',
    ]

    target_role = forms.ChoiceField(
        choices=[(role, role) for role in SUGGESTED_ROLES],
        label='Target role',
        widget=forms.Select(),
    )
    difficulty = forms.ChoiceField(
        choices=[
            ('beginner', 'Beginner'),
            ('intermediate', 'Intermediate'),
            ('advanced', 'Advanced'),
        ],
        initial='intermediate',
    )
    skills = forms.CharField(
        required=False,
        max_length=500,
        label='Skills to focus on (optional)',
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., Python, Django, SQL',
        }),
        help_text='Your latest resume skills are included automatically when available.',
    )
    question_count = forms.TypedChoiceField(
        choices=[(5, '5 questions'), (10, '10 questions'), (15, '15 questions')],
        coerce=int,
        initial=10,
        label='Number of questions',
    )

    def clean_skills(self):
        raw_skills = self.cleaned_data.get('skills', '')
        return list(dict.fromkeys(
            skill.strip() for skill in raw_skills.split(',')
            if skill.strip()
        ))


class MockInterviewAnswerForm(forms.Form):
    answer = forms.CharField(
        required=False,
        max_length=10000,
        widget=forms.Textarea(attrs={
            'rows': 10,
            'placeholder': 'Structure your response, explain your reasoning, and include a specific example where possible.',
        }),
    )
