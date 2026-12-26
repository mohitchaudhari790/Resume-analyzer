(() => {
    const app = document.getElementById('technical-voice-app');
    if (!app) return;

    const byId = id => document.getElementById(id);
    const csrfInput = app.querySelector('[name="csrfmiddlewaretoken"]');
    const statusText = byId('voice-status-text');
    const errorBox = byId('voice-error');
    const transcriptRegion = byId('voice-transcript-region');
    const transcriptInput = byId('voice-transcript');
    const audioConsent = byId('voice-audio-consent');
    const startButton = byId('voice-start');
    const stopRecordingButton = byId('voice-stop-recording');
    const pauseButton = byId('voice-pause');
    const resumeButton = byId('voice-resume');
    const interruptButton = byId('voice-interrupt');
    const messages = byId('voice-messages');
    const emptyState = byId('voice-empty-state');
    let recorder = null;
    let chunks = [];
    let speechAudio = null;
    let conversationId = app.dataset.conversationId ? Number(app.dataset.conversationId) : null;
    let requestPending = false;

    const setStatus = text => { statusText.textContent = text; };
    const showError = text => {
        errorBox.textContent = text;
        errorBox.hidden = !text;
        if (text) setStatus('Needs attention · text fallback remains available');
    };
    const csrfHeaders = () => ({'X-CSRFToken': csrfInput.value});
    const appendMessage = (role, text) => {
        if (emptyState) emptyState.remove();
        const article = document.createElement('article');
        article.className = `tech-chat-message ${role === 'assistant' ? 'is-assistant' : 'is-student'}`;
        const avatar = document.createElement('span');
        avatar.className = 'tech-chat-avatar';
        avatar.textContent = role === 'assistant' ? 'AI' : 'You';
        const content = document.createElement('div');
        const label = document.createElement('small');
        label.textContent = role === 'assistant' ? 'CAREER AI TEACHER' : 'YOU';
        const paragraph = document.createElement('p');
        paragraph.textContent = text;
        content.append(label, paragraph);
        article.append(avatar, content);
        messages.append(article);
        messages.scrollTop = messages.scrollHeight;
    };
    const savedMessages = JSON.parse(byId('voice-initial-messages').textContent);
    savedMessages.forEach(message => {
        if (message && ['user', 'assistant'].includes(message.role) && typeof message.content === 'string') {
            appendMessage(message.role, message.content);
        }
    });
    if (conversationId) setStatus('Saved conversation loaded · follow-up context retained');
    const postJson = async (url, payload) => {
        const response = await fetch(url, {
            method: 'POST',
            headers: {...csrfHeaders(), 'Content-Type': 'application/json', 'Accept': 'application/json'},
            body: JSON.stringify(payload),
            credentials: 'same-origin'
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'The voice request failed.');
        return data;
    };

    const speakAnswer = async text => {
        if (!app.dataset.speechConfigured || app.dataset.speechConfigured !== 'true') {
            setStatus('Answer displayed · speech provider not configured');
            return;
        }
        try {
            setStatus('Generating natural speech…');
            const response = await fetch(app.dataset.speakUrl, {
                method: 'POST',
                headers: {...csrfHeaders(), 'Content-Type': 'application/json'},
                body: JSON.stringify({text, language: byId('voice-language').value}),
                credentials: 'same-origin'
            });
            if (!response.ok) {
                const data = await response.json();
                throw new Error(data.error || 'Speech generation failed.');
            }
            const blob = await response.blob();
            if (speechAudio) URL.revokeObjectURL(speechAudio.src);
            speechAudio = new Audio(URL.createObjectURL(blob));
            speechAudio.addEventListener('ended', () => {
                setStatus('Ready · microphone idle');
                pauseButton.disabled = true;
                resumeButton.disabled = true;
                interruptButton.disabled = true;
            }, {once: true});
            await speechAudio.play();
            setStatus('Speaking · pause, resume, or stop at any time');
            pauseButton.disabled = false;
            resumeButton.disabled = true;
            interruptButton.disabled = false;
        } catch (error) {
            showError(error.message);
        }
    };

    const askTeacher = async text => {
        const question = text.trim();
        if (!question || requestPending) return;
        requestPending = true;
        errorBox.hidden = true;
        appendMessage('user', question);
        setStatus('Teacher is preparing a provider-backed response…');
        try {
            const result = await postJson(app.dataset.askUrl, {
                action: 'ask',
                message: question,
                course: byId('voice-course').value,
                language: byId('voice-language').value,
                topic: byId('voice-topic').value,
                conversation_id: conversationId
            });
            conversationId = result.conversation_id;
            appendMessage('assistant', result.answer);
            await speakAnswer(result.answer);
        } catch (error) {
            showError(error.message);
        } finally {
            requestPending = false;
        }
    };

    const stopSpeech = () => {
        if (speechAudio) {
            speechAudio.pause();
            speechAudio.currentTime = 0;
            URL.revokeObjectURL(speechAudio.src);
            speechAudio = null;
        }
        pauseButton.disabled = true;
        resumeButton.disabled = true;
        interruptButton.disabled = true;
        setStatus('Speech stopped · microphone idle');
    };

    startButton.addEventListener('click', async () => {
        errorBox.hidden = true;
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) {
            showError('Microphone recording is not supported in this browser. Use the text chat below.');
            return;
        }
        if (!audioConsent.checked) {
            showError('Confirm that the audio may be sent to the configured speech provider before recording.');
            return;
        }
        if (app.dataset.speechConfigured !== 'true' || app.dataset.teacherConfigured !== 'true') {
            showError('Configure the real speech and AI providers before using voice. Text fallback remains available.');
            return;
        }
        try {
            const stream = await navigator.mediaDevices.getUserMedia({audio: true});
            const mimeType = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']
                .find(type => MediaRecorder.isTypeSupported(type));
            recorder = mimeType ? new MediaRecorder(stream, {mimeType}) : new MediaRecorder(stream);
            chunks = [];
            recorder.addEventListener('dataavailable', event => {
                if (event.data.size) chunks.push(event.data);
            });
            recorder.addEventListener('stop', () => {
                stream.getTracks().forEach(track => track.stop());
                stopRecordingButton.disabled = true;
                if (chunks.length) transcribeRecording(recorder.mimeType || 'audio/webm');
            }, {once: true});
            recorder.start();
            startButton.disabled = true;
            stopRecordingButton.disabled = false;
            setStatus('Listening · recording stays in this browser until you stop');
        } catch (error) {
            showError(error.name === 'NotAllowedError'
                ? 'Microphone permission was denied. Allow microphone access or use text chat.'
                : 'Could not start the microphone. Check browser permissions or use text chat.');
        }
    });

    const transcribeRecording = async mimeType => {
        if (!audioConsent.checked) {
            chunks = [];
            showError('Audio consent was withdrawn. The recording was discarded without being sent.');
            startButton.disabled = false;
            recorder = null;
            return;
        }
        setStatus('Sending recording for provider transcription…');
        const audioBlob = new Blob(chunks, {type: mimeType});
        chunks = [];
        if (audioBlob.size > 5 * 1024 * 1024) {
            showError('Recording exceeds the 5 MB limit. Record a shorter question.');
            startButton.disabled = false;
            return;
        }
        const extension = mimeType.includes('mp4') ? 'm4a' : 'webm';
        const body = new FormData();
        body.append('audio', audioBlob, `question.${extension}`);
        body.append('language', byId('voice-language').value);
        body.append('csrfmiddlewaretoken', csrfInput.value);
        try {
            const response = await fetch(app.dataset.transcribeUrl, {
                method: 'POST',
                headers: csrfHeaders(),
                body,
                credentials: 'same-origin'
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || 'Speech recognition failed.');
            transcriptInput.value = data.transcript;
            transcriptRegion.hidden = false;
            setStatus('Transcription ready · review or edit before sending');
        } catch (error) {
            showError(error.message);
        } finally {
            startButton.disabled = false;
            recorder = null;
        }
    };

    stopRecordingButton.addEventListener('click', () => {
        if (recorder && recorder.state !== 'inactive') {
            setStatus('Finishing recording…');
            recorder.stop();
        }
    });
    byId('voice-send-transcript').addEventListener('click', async () => {
        const text = transcriptInput.value;
        transcriptRegion.hidden = true;
        await askTeacher(text);
    });
    byId('voice-text-form').addEventListener('submit', async event => {
        event.preventDefault();
        const field = byId('voice-text');
        const value = field.value;
        field.value = '';
        await askTeacher(value);
    });
    pauseButton.addEventListener('click', () => {
        if (speechAudio && !speechAudio.paused) {
            speechAudio.pause();
            setStatus('Speech paused');
            pauseButton.disabled = true;
            resumeButton.disabled = false;
        }
    });
    resumeButton.addEventListener('click', async () => {
        if (speechAudio && speechAudio.paused) {
            try {
                await speechAudio.play();
                setStatus('Speaking · pause, resume, or stop at any time');
                pauseButton.disabled = false;
                resumeButton.disabled = true;
            } catch (error) {
                showError('Speech could not resume. Press stop or try a text response.');
            }
        }
    });
    interruptButton.addEventListener('click', stopSpeech);
    if (app.dataset.teacherConfigured !== 'true') setStatus('AI provider not configured · text UI available, no simulated replies');
})();
