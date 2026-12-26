import json
import logging
import os
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)


class TeacherConfigurationError(Exception):
    pass


class TeacherProviderError(Exception):
    pass


class CompilerConfigurationError(Exception):
    pass


class CompilerProviderError(Exception):
    pass


class SpeechConfigurationError(Exception):
    pass


class SpeechProviderError(Exception):
    pass


def _validate_provider_url(url, setting_name):
    parsed = urlsplit(url)
    if parsed.scheme not in {'https', 'http'} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f'{setting_name} must be a valid HTTP(S) provider base URL without embedded credentials.')
    if parsed.scheme == 'http' and parsed.hostname not in {'localhost', '127.0.0.1', '::1'}:
        raise ValueError(f'{setting_name} must use HTTPS except for a local development provider.')
    if parsed.query or parsed.fragment:
        raise ValueError(f'{setting_name} must not include a query string or fragment.')
    return parsed


def teacher_is_configured():
    try:
        teacher_configuration()
    except TeacherConfigurationError:
        return False
    return True


def teacher_configuration():
    api_key = os.getenv('CAREER_AI_TEACHER_API_KEY', '').strip()
    model = os.getenv('CAREER_AI_TEACHER_MODEL', '').strip()
    base_url = os.getenv('CAREER_AI_TEACHER_BASE_URL', 'https://api.openai.com/v1').strip().rstrip('/')
    if not api_key or not model:
        raise TeacherConfigurationError(
            'AI teacher is not configured. Set CAREER_AI_TEACHER_API_KEY and CAREER_AI_TEACHER_MODEL. '
            'For an OpenAI-compatible provider, optionally set CAREER_AI_TEACHER_BASE_URL.'
        )
    try:
        _validate_provider_url(base_url, 'CAREER_AI_TEACHER_BASE_URL')
    except ValueError as error:
        raise TeacherConfigurationError(str(error)) from None
    return api_key, model, base_url


def ask_teacher(messages, language, course_title, topic, assistant_type='programming'):
    api_key, model, base_url = teacher_configuration()
    language_names = {
        'en': 'English',
        'hi': 'Hindi',
        'hinglish': 'Hinglish (Hindi written naturally with English technical terms)',
        'mr': 'Marathi',
    }
    if assistant_type == 'global':
        persona = (
            'You are CAREER AI, a helpful career and placement-preparation assistant. Answer questions about '
            'career planning, resumes, job search, aptitude practice, interviews, and technical learning. '
            'Be accurate, practical, and concise; explain technical ideas clearly when asked. Never claim to '
            'inspect private account data, complete an action, or access a page unless the request provides '
            'that information. State uncertainty and limitations clearly.'
        )
    else:
        persona = (
            'You are CAREER AI Programming Teacher. Teach accurately and step by step; explain code line by line '
            'when asked, diagnose errors from provided evidence, and give practical examples, exercises, and quizzes '
            'when useful. Do not claim to run code or know unprovided project details. State uncertainty clearly.'
        )
    system_message = (
        f'{persona} Respond in {language_names.get(language, "English")}. '
        f'Current course: {course_title}. Current topic: {topic or "course overview"}.'
    )
    payload = json.dumps({
        'model': model,
        'messages': [{'role': 'system', 'content': system_message}, *messages[-12:]],
        'temperature': 0.3,
    }).encode('utf-8')
    request = Request(
        f'{base_url}/chat/completions',
        data=payload,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        },
        method='POST',
    )
    try:
        with urlopen(request, timeout=25) as response:
            result = json.loads(response.read(256_000).decode('utf-8'))
        if not isinstance(result, dict):
            raise ValueError('Provider returned an invalid response.')
        answer = result['choices'][0]['message']['content']
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError('Provider returned an empty answer.')
        return answer.strip()[:12000]
    except HTTPError as error:
        logger.exception('CAREER AI teacher provider rejected the request.')
        if error.code in {401, 403}:
            raise TeacherProviderError(
                'The AI provider rejected its configured credentials. Check the server-side API key and model access.'
            ) from None
        if error.code == 429:
            raise TeacherProviderError(
                'The AI provider rate limit was reached. Wait briefly and try again.'
            ) from None
        raise TeacherProviderError(
            f'The AI provider request failed with HTTP {error.code}. Check provider availability and settings.'
        ) from None
    except (URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError):
        logger.exception('CAREER AI teacher provider request failed.')
        raise TeacherProviderError(
            'The configured AI provider did not return a usable response. Please retry shortly.'
        ) from None


COMPILER_LANGUAGE_IDS = {
    'python': 71,
    'c': 50,
    'cpp': 54,
    'java': 62,
    'javascript': 63,
    'sql': 82,
    'php': 68,
    'csharp': 51,
    'go': 60,
    'kotlin': 78,
    'typescript': 74,
}


def compiler_configuration():
    base_url = os.getenv('CAREER_AI_COMPILER_URL', '').strip().rstrip('/')
    if not base_url:
        raise CompilerConfigurationError(
            'Online code execution is not configured. Set CAREER_AI_COMPILER_URL to a trusted Judge0-compatible endpoint. '
            'Optionally set CAREER_AI_COMPILER_API_KEY for its X-Auth-Token.'
        )
    try:
        _validate_provider_url(base_url, 'CAREER_AI_COMPILER_URL')
    except ValueError as error:
        raise CompilerConfigurationError(str(error)) from None
    return base_url, os.getenv('CAREER_AI_COMPILER_API_KEY', '').strip()


def compiler_is_configured():
    try:
        compiler_configuration()
    except CompilerConfigurationError:
        return False
    return True


def compile_code(language, source_code, stdin=''):
    base_url, api_key = compiler_configuration()
    if language not in COMPILER_LANGUAGE_IDS:
        raise ValueError('Choose a supported programming language.')
    payload = json.dumps({
        'source_code': source_code,
        'language_id': COMPILER_LANGUAGE_IDS[language],
        'stdin': stdin,
        'cpu_time_limit': 3,
        'cpu_extra_time': 1,
        'wall_time_limit': 5,
        'memory_limit': 128000,
        'stack_limit': 64000,
        'max_processes_and_or_threads': 30,
        'max_file_size': 1024,
    }).encode('utf-8')
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if api_key:
        headers['X-Auth-Token'] = api_key
    request = Request(
        f'{base_url}/submissions?base64_encoded=false&wait=true',
        data=payload,
        headers=headers,
        method='POST',
    )
    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read(128_000).decode('utf-8'))
        if not isinstance(result, dict):
            raise ValueError('Provider returned an invalid response.')
        status_data = result.get('status') or {}
        if not isinstance(status_data, dict):
            raise ValueError('Provider returned an invalid status.')
        status = status_data.get('description', 'Execution finished')
        output = result.get('stdout') or result.get('compile_output') or result.get('stderr') or 'No output.'
        return {
            'status': str(status)[:120],
            'output': str(output)[:12000],
            'time': result.get('time'),
            'memory': result.get('memory'),
        }
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, TypeError):
        logger.exception('CAREER AI compiler provider request failed.')
        raise CompilerProviderError(
            'The configured code execution provider did not return a usable result. Please retry shortly.'
        ) from None


def speech_configuration():
    api_key = os.getenv('CAREER_AI_SPEECH_API_KEY', '').strip() or os.getenv(
        'CAREER_AI_TEACHER_API_KEY', '',
    ).strip()
    base_url = os.getenv(
        'CAREER_AI_SPEECH_BASE_URL',
        os.getenv('CAREER_AI_TEACHER_BASE_URL', 'https://api.openai.com/v1'),
    ).strip().rstrip('/')
    try:
        _validate_provider_url(base_url, 'CAREER_AI_SPEECH_BASE_URL')
    except ValueError as error:
        raise SpeechConfigurationError(str(error)) from None
    if not api_key:
        raise SpeechConfigurationError(
            'Voice services are not configured. Set CAREER_AI_SPEECH_API_KEY, or configure '
            'CAREER_AI_TEACHER_API_KEY for the same OpenAI-compatible provider.'
        )
    return api_key, base_url


def speech_is_configured():
    try:
        speech_configuration()
    except SpeechConfigurationError:
        return False
    return True


def _speech_request(path, payload, content_type, response_limit):
    api_key, base_url = speech_configuration()
    request = Request(
        f'{base_url}/{path.lstrip("/")}',
        data=payload,
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': content_type,
            'Accept': 'application/json, audio/*',
        },
        method='POST',
    )
    try:
        with urlopen(request, timeout=35) as response:
            data = response.read(response_limit + 1)
        if len(data) > response_limit:
            raise ValueError('Speech provider response exceeded the size limit.')
        return data
    except HTTPError as error:
        logger.exception('CAREER AI speech provider rejected the request.')
        if error.code in {401, 403}:
            raise SpeechProviderError(
                'The speech provider rejected its configured credentials. Check the server-side speech API key and access.'
            ) from None
        if error.code == 429:
            raise SpeechProviderError(
                'The speech provider rate limit was reached. Wait briefly and try again.'
            ) from None
        raise SpeechProviderError(
            f'The speech provider request failed with HTTP {error.code}. Check provider availability and settings.'
        ) from None
    except (URLError, TimeoutError, OSError, ValueError):
        logger.exception('CAREER AI speech provider request failed.')
        raise SpeechProviderError(
            'The configured speech provider did not return a usable response. Please retry.'
        ) from None


def transcribe_audio(audio_bytes, filename, language):
    if not audio_bytes or len(audio_bytes) > 5 * 1024 * 1024:
        raise ValueError('Audio must be non-empty and no larger than 5 MB.')
    api_key, base_url = speech_configuration()
    model = os.getenv('CAREER_AI_STT_MODEL', 'whisper-1').strip()
    if not model:
        raise SpeechConfigurationError('CAREER_AI_STT_MODEL must name a speech-to-text model.')
    boundary = f'career-ai-{uuid.uuid4().hex}'
    mime_type = {
        '.webm': 'audio/webm',
        '.wav': 'audio/wav',
        '.mp3': 'audio/mpeg',
        '.m4a': 'audio/mp4',
        '.ogg': 'audio/ogg',
    }.get(os.path.splitext(filename.lower())[1], 'application/octet-stream')
    body = bytearray()

    def field(name, value):
        body.extend(f'--{boundary}\r\n'.encode())
        body.extend(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode())
        body.extend(value.encode())
        body.extend(b'\r\n')

    field('model', model)
    if language in {'en', 'hi', 'mr'}:
        field('language', {'en': 'en', 'hi': 'hi', 'mr': 'mr'}[language])
    body.extend(f'--{boundary}\r\n'.encode())
    safe_filename = os.path.basename(filename)[:100] or 'question.webm'
    body.extend(
        f'Content-Disposition: form-data; name="file"; filename="{safe_filename}"\r\n'.encode()
    )
    body.extend(f'Content-Type: {mime_type}\r\n\r\n'.encode())
    body.extend(audio_bytes)
    body.extend(f'\r\n--{boundary}--\r\n'.encode())
    request = Request(
        f'{base_url}/audio/transcriptions',
        data=bytes(body),
        headers={
            'Authorization': f'Bearer {api_key}',
            'Content-Type': f'multipart/form-data; boundary={boundary}',
            'Accept': 'application/json',
        },
        method='POST',
    )
    try:
        with urlopen(request, timeout=35) as response:
            result = json.loads(response.read(16_384).decode('utf-8'))
        text = result.get('text') if isinstance(result, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError('Speech provider returned an empty transcript.')
        return text.strip()[:4000]
    except HTTPError as error:
        logger.exception('CAREER AI speech-to-text provider rejected the request.')
        if error.code in {401, 403}:
            raise SpeechProviderError(
                'The speech provider rejected its configured credentials. Check the server-side speech API key and access.'
            ) from None
        if error.code == 429:
            raise SpeechProviderError(
                'The speech provider rate limit was reached. Wait briefly and try again.'
            ) from None
        raise SpeechProviderError(
            f'Speech-to-text failed with HTTP {error.code}. Check provider availability and settings.'
        ) from None
    except (URLError, TimeoutError, OSError, ValueError, TypeError):
        logger.exception('CAREER AI speech-to-text request failed.')
        raise SpeechProviderError(
            'Speech recognition did not return a usable transcript. Retry or use text chat.'
        ) from None


def synthesize_speech(text, language):
    if not text or len(text) > 12000:
        raise ValueError('Speech text must be non-empty and no longer than 12,000 characters.')
    model = os.getenv('CAREER_AI_TTS_MODEL', 'tts-1').strip()
    voice = os.getenv('CAREER_AI_TTS_VOICE', 'alloy').strip()
    if not model or not voice:
        raise SpeechConfigurationError('CAREER_AI_TTS_MODEL and CAREER_AI_TTS_VOICE must be configured.')
    language_instructions = {
        'en': 'Speak naturally in English.',
        'hi': 'Speak naturally in Hindi.',
        'hinglish': 'Speak naturally in Hinglish, preserving common English technical terms.',
        'mr': 'Speak naturally in Marathi.',
    }
    payload = {
        'model': model,
        'voice': voice,
        'input': text,
        'response_format': 'mp3',
    }
    if model.startswith('gpt-4o-mini-tts'):
        payload['instructions'] = language_instructions.get(language, language_instructions['en'])
    payload = json.dumps(payload).encode('utf-8')
    return _speech_request('/audio/speech', payload, 'application/json', 4 * 1024 * 1024)
