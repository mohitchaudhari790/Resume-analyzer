from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .appearance_forms import AppearanceSettingsForm
from .models import AppearancePreference, DEFAULT_APPEARANCE_THEME


@login_required
def appearance_settings(request):
    preference = AppearancePreference.objects.filter(user=request.user).first()
    saved_theme = preference.theme if preference else DEFAULT_APPEARANCE_THEME
    saved_custom_color = preference.custom_color if preference else ''
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'reset':
            if preference:
                preference.delete()
            messages.success(request, 'Appearance reset to the default theme.')
            return redirect('appearance_settings')
        if action != 'save':
            form = AppearanceSettingsForm(request.POST, instance=preference)
            form.add_error(None, 'Choose a valid appearance action.')
        else:
            form = AppearanceSettingsForm(request.POST, instance=preference)
            if form.is_valid():
                preference = form.save(commit=False)
                preference.user = request.user
                preference.save()
                messages.success(request, 'Your appearance preferences have been saved.')
                return redirect('appearance_settings')
    else:
        if preference is None:
            preference = AppearancePreference(
                user=request.user,
                theme=DEFAULT_APPEARANCE_THEME,
            )
        form = AppearanceSettingsForm(instance=preference)

    return render(request, 'portal/appearance_settings.html', {
        'form': form,
        'appearance_theme': form['theme'].value() or DEFAULT_APPEARANCE_THEME,
        'appearance_custom_color': form['custom_color'].value() or '',
        'saved_theme': saved_theme,
        'saved_custom_color': saved_custom_color,
    })
