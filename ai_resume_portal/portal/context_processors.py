from .technical_services import speech_is_configured, teacher_is_configured


def voice_assistant_configuration(request):
    if not request.user.is_authenticated:
        return {}
    return {
        'voice_teacher_configured': teacher_is_configured(),
        'voice_speech_configured': speech_is_configured(),
    }
