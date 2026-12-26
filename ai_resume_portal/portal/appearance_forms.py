from django import forms

from .models import AppearancePreference


class AppearanceSettingsForm(forms.ModelForm):
    class Meta:
        model = AppearancePreference
        fields = ['theme', 'custom_color']
        widgets = {
            'theme': forms.RadioSelect,
            'custom_color': forms.TextInput(attrs={
                'maxlength': 7,
                'placeholder': '#4F46E5',
                'autocomplete': 'off',
                'spellcheck': 'false',
                'data-theme-hex': '',
            }),
        }
