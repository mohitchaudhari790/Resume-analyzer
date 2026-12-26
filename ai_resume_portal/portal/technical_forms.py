from django import forms

from .technical_curriculum import COURSES


COURSE_CHOICES = [(slug, title) for slug, title, _ in COURSES]
LANGUAGE_CHOICES = [(slug, title) for slug, title, _ in COURSES]
CHAT_LANGUAGE_CHOICES = [
    ('en', 'English'),
    ('hi', 'Hindi'),
    ('hinglish', 'Hinglish'),
    ('mr', 'Marathi'),
]


class TeacherQuestionForm(forms.Form):
    course = forms.ChoiceField(choices=COURSE_CHOICES)
    topic = forms.CharField(max_length=120, required=False)
    language = forms.ChoiceField(choices=CHAT_LANGUAGE_CHOICES, initial='en')
    message = forms.CharField(
        max_length=4000,
        widget=forms.Textarea(attrs={'rows': 4, 'placeholder': 'Ask a programming question…'}),
    )


class CompilerForm(forms.Form):
    action = forms.CharField(required=False, widget=forms.HiddenInput())
    language = forms.ChoiceField(choices=LANGUAGE_CHOICES)
    snippet_title = forms.CharField(max_length=120, required=False)
    source_code = forms.CharField(
        max_length=12000,
        widget=forms.Textarea(attrs={'rows': 16, 'spellcheck': 'false'}),
    )
    stdin = forms.CharField(
        max_length=2000,
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'spellcheck': 'false'}),
    )
    send_to_provider = forms.BooleanField(
        required=True,
        label='I understand my code and input will be sent to the configured code execution provider.',
    )

    def clean_source_code(self):
        source_code = self.cleaned_data['source_code']
        if not source_code.strip():
            raise forms.ValidationError('Enter source code before running it.')
        return source_code


class CodeSnippetForm(forms.Form):
    title = forms.CharField(max_length=120)
    language = forms.ChoiceField(choices=LANGUAGE_CHOICES)
    source_code = forms.CharField(max_length=12000)

    def clean_source_code(self):
        source_code = self.cleaned_data['source_code']
        if not source_code.strip():
            raise forms.ValidationError('A saved snippet must include source code.')
        return source_code
