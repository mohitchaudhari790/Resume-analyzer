(() => {
    const root = document.getElementById('career-ai-voice');
    if (!root) return;

    const byId = id => document.getElementById(id);
    const panel = byId('global-voice-panel');
    const toggle = byId('global-voice-toggle');
    const closeButton = byId('global-voice-close');
    const startButton = byId('global-voice-start');
    const stopRecordingButton = byId('global-voice-stop-recording');
    const language = byId('global-voice-language');
    const consent = byId('global-voice-consent');
    const status = byId('global-voice-status');
    const orb = byId('global-voice-orb');
    const orbCaption = byId('global-voice-orb-caption');
    const waveformCanvas = byId('global-voice-waveform');
    const transcriptRegion = byId('global-voice-transcript');
    const transcriptText = byId('global-voice-transcript-text');
    const conversation = byId('global-voice-conversation');
    const errorBox = byId('global-voice-error');
    const textForm = byId('global-voice-text-form');
    const textInput = byId('global-voice-command');
    const pauseButton = byId('global-voice-pause');
    const replayButton = byId('global-voice-replay');
    const muteButton = byId('global-voice-mute');
    const stopSpeechButton = byId('global-voice-stop-speech');
    const confirmPanel = byId('global-voice-confirm');
    const confirmMessage = byId('global-voice-confirm-message');
    const confirmYes = byId('global-voice-confirm-yes');
    const confirmNo = byId('global-voice-confirm-no');
    const csrfToken = root.querySelector('[name="csrfmiddlewaretoken"]')?.value;

    const CONVERSATION_KEY = 'career-ai-global-voice-conversation';
    const MAX_AUDIO_BYTES = 5 * 1024 * 1024;
    const MAX_RECORDING_MS = 45_000;
    const validCourses = new Set([
        'python', 'c', 'cpp', 'java', 'javascript', 'sql', 'php',
        'csharp', 'go', 'kotlin', 'typescript', 'career-assistant',
    ]);

    let recorder = null;
    let mediaStream = null;
    let recordingRequestId = 0;
    let audioContext = null;
    let audioAnalyser = null;
    let waveformSource = null;
    let waveformFrame = 0;
    const audioElementSources = new WeakMap();
    let recordingChunks = [];
    let recordingTimer = null;
    let discardRecording = false;
    let currentAudio = null;
    let currentAudioUrl = null;
    let pendingAction = null;
    let requestPending = false;
    let voiceOperationPending = false;
    let currentCourse = 'career-assistant';

    const setState = (state, message) => {
        status.textContent = message;
        status.dataset.state = state;
        orb.dataset.state = state;
        orb.setAttribute('aria-label', `Assistant ${state}`);
        const captions = {
            idle: 'Ready when you are',
            listening: 'Listening to you',
            thinking: 'Thinking through your question',
            speaking: 'Speaking a response',
            processing: 'Processing your request',
            error: 'Needs attention',
        };
        orbCaption.textContent = captions[state] || captions.idle;
    };

    const stopWaveform = () => {
        if (waveformFrame) window.cancelAnimationFrame(waveformFrame);
        waveformFrame = 0;
        if (waveformSource) waveformSource.disconnect();
        if (audioAnalyser) {
            audioAnalyser.disconnect();
            audioAnalyser = null;
        }
        waveformSource = null;
        const context = waveformCanvas.getContext('2d');
        if (context) context.clearRect(0, 0, waveformCanvas.width, waveformCanvas.height);
        waveformCanvas.dataset.active = 'false';
    };

    const renderWaveform = () => {
        if (!audioAnalyser) return;
        const context = waveformCanvas.getContext('2d');
        if (!context) return;
        const ratio = window.devicePixelRatio || 1;
        const width = Math.max(1, waveformCanvas.clientWidth);
        const height = Math.max(1, waveformCanvas.clientHeight);
        if (waveformCanvas.width !== Math.round(width * ratio) || waveformCanvas.height !== Math.round(height * ratio)) {
            waveformCanvas.width = Math.round(width * ratio);
            waveformCanvas.height = Math.round(height * ratio);
        }
        context.setTransform(ratio, 0, 0, ratio, 0, 0);
        const samples = new Uint8Array(audioAnalyser.fftSize);
        audioAnalyser.getByteTimeDomainData(samples);
        context.clearRect(0, 0, width, height);
        context.beginPath();
        context.lineWidth = 2;
        context.strokeStyle = getComputedStyle(root).getPropertyValue('--color-brand-bright').trim() || '#8b8cff';
        context.shadowBlur = 9;
        context.shadowColor = getComputedStyle(root).getPropertyValue('--color-accent').trim() || '#38bdf8';
        const step = width / samples.length;
        for (let index = 0; index < samples.length; index += 1) {
            const x = index * step;
            const y = (samples[index] / 255) * height;
            if (index === 0) context.moveTo(x, y);
            else context.lineTo(x, y);
        }
        context.stroke();
        waveformFrame = window.requestAnimationFrame(renderWaveform);
    };

    const connectWaveform = async ({stream = null, audio = null} = {}) => {
        stopWaveform();
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!AudioContext) return false;
        try {
            audioContext ||= new AudioContext();
            if (audioContext.state === 'suspended') await audioContext.resume();
            audioAnalyser = audioContext.createAnalyser();
            audioAnalyser.fftSize = 512;
            if (stream) {
                waveformSource = audioContext.createMediaStreamSource(stream);
                waveformSource.connect(audioAnalyser);
            } else if (audio) {
                waveformSource = audioElementSources.get(audio);
                if (!waveformSource) {
                    waveformSource = audioContext.createMediaElementSource(audio);
                    audioElementSources.set(audio, waveformSource);
                }
                waveformSource.connect(audioAnalyser);
                audioAnalyser.connect(audioContext.destination);
            } else {
                stopWaveform();
                return false;
            }
            waveformCanvas.dataset.active = 'true';
            renderWaveform();
            return true;
        } catch (error) {
            stopWaveform();
            return false;
        }
    };

    const pauseWaveform = () => {
        if (waveformFrame) window.cancelAnimationFrame(waveformFrame);
        waveformFrame = 0;
    };

    const showError = message => {
        errorBox.textContent = message;
        errorBox.hidden = !message;
        if (message) setState('error', message);
        else setState('idle', 'Ready · microphone idle');
    };

    const csrfHeaders = () => {
        if (!csrfToken) throw new Error('The secure request token is unavailable. Reload the page and try again.');
        return {'X-CSRFToken': csrfToken};
    };

    const readJsonResponse = async response => {
        let payload;
        try {
            payload = await response.json();
        } catch (error) {
            throw new Error(response.status === 403
                ? 'Your secure session expired. Reload the page and try again.'
                : 'The voice service returned an unreadable response. Please retry.');
        }
        if (!response.ok) throw new Error(payload.error || 'The voice request failed. Please retry.');
        return payload;
    };

    const postJson = async (url, payload) => {
        const response = await fetch(url, {
            method: 'POST',
            headers: {...csrfHeaders(), 'Content-Type': 'application/json', 'Accept': 'application/json'},
            body: JSON.stringify(payload),
            credentials: 'same-origin',
        });
        return readJsonResponse(response);
    };

    const appendMessage = (role, text) => {
        const article = document.createElement('article');
        article.className = 'global-voice-message';
        article.dataset.role = role;
        const label = document.createElement('span');
        label.className = 'global-voice-message-label';
        label.textContent = role === 'assistant' ? 'CAREER AI' : 'YOU';
        const body = document.createElement('div');
        body.textContent = text;
        article.append(label, body);
        conversation.append(article);
        conversation.scrollTop = conversation.scrollHeight;
    };

    const updateTranscript = text => {
        transcriptText.textContent = text;
        transcriptRegion.hidden = !text;
    };

    const getConversation = () => {
        try {
            const value = JSON.parse(window.sessionStorage.getItem(CONVERSATION_KEY) || 'null');
            if (value && Number.isInteger(value.id) && validCourses.has(value.course)) return value;
        } catch (error) {
            try {
                window.sessionStorage.removeItem(CONVERSATION_KEY);
            } catch (storageError) {
                // Continue without a tab-persisted conversation pointer.
            }
        }
        return null;
    };

    const saveConversation = (id, course) => {
        try {
            window.sessionStorage.setItem(CONVERSATION_KEY, JSON.stringify({id, course}));
        } catch (error) {
            // The server conversation still works for the current page if storage is unavailable.
        }
    };

    const currentPageContext = () => {
        const path = window.location.pathname;
        const courseMatch = path.match(/\/technical\/courses\/([a-z0-9-]+)\//i);
        const queryCourse = new URLSearchParams(window.location.search).get('language');
        const pageCourse = (courseMatch && courseMatch[1]) || queryCourse;
        const savedConversation = getConversation();
        currentCourse = validCourses.has(pageCourse)
            ? pageCourse
            : (savedConversation ? savedConversation.course : 'career-assistant');

        const heading = document.querySelector('main h1')?.textContent?.trim().replace(/\s+/g, ' ');
        const module = path.split('/').filter(Boolean).slice(0, 2).join(' · ') || 'dashboard';
        return `${module}${heading ? ` · ${heading}` : ''}`.slice(0, 120);
    };

    const stopPlayback = (reset = true) => {
        if (!currentAudio) return;
        currentAudio.pause();
        if (reset) currentAudio.currentTime = 0;
        pauseWaveform();
        setSpeechControls(Boolean(currentAudioUrl), false);
        if (!requestPending && !recorder) setState('idle', 'Speech interrupted · ready for another question');
    };

    const setSpeechControls = (available, playing) => {
        pauseButton.disabled = !available;
        replayButton.disabled = !available;
        muteButton.disabled = !available;
        stopSpeechButton.disabled = !available;
        pauseButton.innerHTML = playing
            ? '<i class="fas fa-pause" aria-hidden="true"></i> Pause'
            : '<i class="fas fa-play" aria-hidden="true"></i> Play';
    };

    const releaseCurrentAudio = () => {
        stopWaveform();
        if (currentAudio) {
            currentAudio.pause();
            currentAudio.src = '';
            currentAudio = null;
        }
        if (currentAudioUrl) {
            URL.revokeObjectURL(currentAudioUrl);
            currentAudioUrl = null;
        }
        setSpeechControls(false, false);
        muteButton.setAttribute('aria-pressed', 'false');
        muteButton.innerHTML = '<i class="fas fa-volume-xmark" aria-hidden="true"></i> Mute';
    };

    const playCurrentAudio = async (restart = false) => {
        if (!currentAudio) return;
        try {
            if (restart || currentAudio.ended) currentAudio.currentTime = 0;
            await currentAudio.play();
            setSpeechControls(true, true);
            setState('speaking', 'Speaking · pause, replay, mute, or interrupt');
            connectWaveform({audio: currentAudio});
        } catch (error) {
            setSpeechControls(true, false);
            if (error.name === 'NotAllowedError') {
                setState('idle', 'Response ready · press Play to hear it');
            } else {
                showError('Spoken audio could not play. Your answer is still available as text.');
            }
        }
    };

    const speakAnswer = async text => {
        setState('thinking', 'Generating a spoken answer from the configured TTS provider…');
        try {
            const response = await fetch(root.dataset.voiceSpeakUrl, {
                method: 'POST',
                headers: {...csrfHeaders(), 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'},
                body: JSON.stringify({text, language: language.value}),
                credentials: 'same-origin',
            });
            if (!response.ok) {
                let payload = {};
                try {
                    payload = await response.json();
                } catch (error) {
                    // Report the provider status without exposing response bodies.
                }
                throw new Error(payload.error || 'The speech provider could not generate audio. The text answer is available.');
            }
            const audioBlob = await response.blob();
            if (!audioBlob.size) throw new Error('The speech provider returned empty audio. The text answer is available.');
            releaseCurrentAudio();
            currentAudioUrl = URL.createObjectURL(audioBlob);
            currentAudio = new Audio(currentAudioUrl);
            currentAudio.addEventListener('ended', () => {
                setSpeechControls(true, false);
                pauseWaveform();
                setState('idle', 'Response complete · replay it or ask a follow-up');
            });
            currentAudio.addEventListener('error', () => {
                showError('The spoken response could not be decoded. Your text answer is still available.');
            });
            await playCurrentAudio(true);
        } catch (error) {
            showError(error.message);
        } finally {
            voiceOperationPending = false;
            if (!recorder) startButton.disabled = false;
        }
    };

    const askTeacher = async (rawText, fromVoice = false) => {
        const message = rawText.trim();
        if (!message || requestPending) return;
        requestPending = true;
        errorBox.hidden = true;
        appendMessage('user', message);
        setState('thinking', 'Sending your question to the configured AI teacher…');
        try {
            const savedConversation = getConversation();
            const course = savedConversation ? savedConversation.course : currentCourse;
            const result = await postJson(root.dataset.voiceAskUrl, {
                action: 'ask',
                message,
                course,
                language: language.value,
                topic: currentPageContext(),
                conversation_id: savedConversation ? savedConversation.id : null,
            });
            if (!Number.isInteger(result.conversation_id) || typeof result.answer !== 'string' || !result.answer.trim()) {
                throw new Error('The AI provider returned an incomplete response. Please retry.');
            }
            saveConversation(result.conversation_id, course);
            appendMessage('assistant', result.answer);
            if (fromVoice) updateTranscript(message);
            await speakAnswer(result.answer);
        } catch (error) {
            showError(error.message);
        } finally {
            requestPending = false;
        }
    };

    const speechExtension = mimeType => {
        const normalizedType = (mimeType || '').toLowerCase();
        if (normalizedType.includes('mp4')) return 'm4a';
        if (normalizedType.includes('ogg')) return 'ogg';
        if (normalizedType.includes('wav')) return 'wav';
        if (normalizedType.includes('mpeg') || normalizedType.includes('mp3')) return 'mp3';
        if (normalizedType.includes('webm')) return 'webm';
        throw new Error('The browser produced an unsupported recording format. Try another browser or type your question.');
    };

    const transcribeAndAsk = async mimeType => {
        voiceOperationPending = true;
        startButton.disabled = true;
        const recording = new Blob(recordingChunks, {type: mimeType || 'audio/webm'});
        recordingChunks = [];
        if (recording.size > MAX_AUDIO_BYTES) {
            showError('Recording exceeds the 5 MB limit. Record a shorter question.');
            voiceOperationPending = false;
            startButton.disabled = false;
            return;
        }
        if (!recording.size) {
            showError('No audio was recorded. Try again or type your question.');
            voiceOperationPending = false;
            startButton.disabled = false;
            return;
        }

        setState('thinking', 'Transcribing your recording with the configured speech provider…');
        const body = new FormData();
        try {
            body.append('audio', recording, `question.${speechExtension(recording.type)}`);
            body.append('language', language.value);
            const response = await fetch(root.dataset.voiceTranscribeUrl, {
                method: 'POST',
                headers: csrfHeaders(),
                body,
                credentials: 'same-origin',
            });
            const result = await readJsonResponse(response);
            if (typeof result.transcript !== 'string' || !result.transcript.trim()) {
                throw new Error('Speech recognition returned no transcript. Try again or type your question.');
            }
            updateTranscript(result.transcript.trim());
            await askTeacher(result.transcript, true);
        } catch (error) {
            showError(error.message);
        }
    };

    const cleanupRecording = () => {
        if (recordingTimer) window.clearTimeout(recordingTimer);
        recordingTimer = null;
        if (mediaStream) {
            mediaStream.getTracks().forEach(track => track.stop());
            mediaStream = null;
        }
        stopWaveform();
        recorder = null;
        startButton.disabled = false;
        stopRecordingButton.disabled = true;
    };

    const startRecording = async () => {
        errorBox.hidden = true;
        if (requestPending || voiceOperationPending || recorder) return;
        if (root.dataset.teacherConfigured !== 'true') {
            showError('AI replies are unavailable until CAREER_AI_TEACHER_API_KEY and CAREER_AI_TEACHER_MODEL are configured on the Django server.');
            return;
        }
        if (root.dataset.speechConfigured !== 'true') {
            showError('Voice input is unavailable until a speech provider is configured on the Django server. You can still type a question.');
            return;
        }
        if (!consent.checked) {
            showError('Give consent before recording; the audio is sent to the configured provider for transcription.');
            return;
        }
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
            const secureContextRequired = !window.isSecureContext
                && !['localhost', '127.0.0.1', '::1'].includes(window.location.hostname);
            showError(secureContextRequired
                ? 'Microphone access requires HTTPS (localhost is allowed). Open the secure site or type your question.'
                : 'Microphone recording is not supported in this browser. Type your question instead.');
            return;
        }

        releaseCurrentAudio();
        stopPlayback();
        setState('processing', 'Requesting microphone permission…');
        const requestId = ++recordingRequestId;
        try {
            mediaStream = await navigator.mediaDevices.getUserMedia({audio: true});
            if (requestId !== recordingRequestId) {
                mediaStream.getTracks().forEach(track => track.stop());
                mediaStream = null;
                setState('idle', 'Microphone request cancelled');
                return;
            }
            const preferred = [
                'audio/webm;codecs=opus', 'audio/webm', 'audio/mp4',
                'audio/ogg;codecs=opus', 'audio/ogg', 'audio/wav',
            ];
            const mimeType = window.MediaRecorder.isTypeSupported
                ? preferred.find(type => window.MediaRecorder.isTypeSupported(type))
                : '';
            recorder = mimeType
                ? new window.MediaRecorder(mediaStream, {mimeType})
                : new window.MediaRecorder(mediaStream);
            recordingChunks = [];
            discardRecording = false;
            recorder.addEventListener('dataavailable', event => {
                if (event.data.size) recordingChunks.push(event.data);
            });
            recorder.addEventListener('stop', () => {
                const recordedType = recorder?.mimeType || mimeType || 'audio/webm';
                cleanupRecording();
                if (consent.checked && !discardRecording) transcribeAndAsk(recordedType);
                else {
                    recordingChunks = [];
                    setState('idle', 'Recording discarded · no audio was sent');
                }
            }, {once: true});
            recorder.addEventListener('error', () => {
                cleanupRecording();
                recordingChunks = [];
                stopWaveform();
                showError('The browser failed while recording. Try again or type your question.');
            }, {once: true});
            recorder.start();
            connectWaveform({stream: mediaStream});
            startButton.disabled = true;
            stopRecordingButton.disabled = false;
            setState('listening', 'Listening · audio stays in this browser until you stop');
            recordingTimer = window.setTimeout(() => {
                if (recorder && recorder.state !== 'inactive') recorder.stop();
            }, MAX_RECORDING_MS);
        } catch (error) {
            cleanupRecording();
            showError(error.name === 'NotAllowedError'
                ? 'Microphone permission was denied. Allow access in browser settings or type your question.'
                : 'Could not start the microphone. Check browser permissions or type your question.');
        }
    };

    const stopRecording = (discard = false) => {
        if (recorder && recorder.state !== 'inactive') {
            discardRecording = discard;
            setState('processing', discard ? 'Discarding recording…' : 'Finishing recording…');
            recorder.stop();
        } else if (discard) {
            recordingRequestId += 1;
        }
    };

    const normalize = value => value
        .normalize('NFC')
        .toLocaleLowerCase()
        .replace(/[.,!?;:।॥]/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();

    const containsAlias = (text, aliases) => aliases.some(alias => text.includes(normalize(alias)));

    const mainDestinations = [
        {url: 'dashboardUrl', aliases: ['dashboard', 'डैशबोर्ड', 'डॅशबोर्ड']},
        {url: 'resumeUrl', aliases: ['resume analyzer', 'resume analysis', 'resume', 'रिज़्यूमे एनालाइज़र', 'रिज्यूमे एनालाइजर', 'रेझ्युमे', 'रिझ्युमे']},
        {url: 'technicalUrl', aliases: ['technical preparation', 'technical prep', 'टेक्निकल प्रिपरेशन', 'तांत्रिक तयारी']},
        {url: 'aptitudeUrl', aliases: ['aptitude preparation', 'aptitude prep', 'aptitude', 'एप्टीट्यूड', 'अभिक्षमता', 'अॅप्टिट्यूड']},
        {url: 'interviewUrl', aliases: ['mock interview', 'mock interviews', 'मॉक इंटरव्यू', 'मॉक मुलाखत', 'मुलाखत सराव']},
        {url: 'jobsUrl', aliases: ['job listings', 'jobs', 'job list', 'नोकरी', 'जॉब्स', 'नोकऱ्या']},
    ];

    const contextualDestinations = [
        {scope: '/technical/', url: 'technicalCompilerUrl', aliases: ['code compiler', 'compiler', 'कंपाइलर']},
        {scope: '/technical/', url: 'technicalArenaUrl', aliases: ['coding arena', 'coding practice', 'कोडिंग एरिना', 'कोडिंग सराव']},
        {scope: '/technical/', url: 'technicalVoiceUrl', aliases: ['voice teacher', 'technical voice teacher', 'व्हॉइस टीचर', 'आवाज शिक्षक']},
        {scope: '/technical/', url: 'technicalAssessmentsUrl', aliases: ['technical assessment', 'technical assessments', 'assessment history', 'तांत्रिक चाचणी']},
        {scope: '/technical/', url: 'technicalCoreUrl', aliases: ['core cs', 'computer science subjects', 'कोअर सीएस', 'संगणक शास्त्र']},
        {scope: '/technical/', url: 'technicalPerformanceUrl', aliases: ['technical performance', 'learning performance', 'प्रगती', 'कामगिरी']},
        {scope: '/aptitude/', url: 'aptitudeHistoryUrl', aliases: ['aptitude history', 'test history', 'मागील चाचण्या', 'चाचणी इतिहास']},
        {scope: '/mock-interviews/', url: 'interviewHistoryUrl', aliases: ['interview history', 'past interviews', 'मुलाखत इतिहास', 'मागील मुलाखती']},
        {scope: '/mock-interviews/', url: 'interviewUrl', aliases: ['start interview', 'new interview', 'नवीन मुलाखत', 'मुलाखत सुरू']},
        {scope: '/upload-resume/', url: 'savedResumesUrl', aliases: ['saved resumes', 'my resumes', 'सेव्ह केलेले रेझ्युमे']},
        {scope: '/analyze-resume/', url: 'savedResumesUrl', aliases: ['saved resumes', 'my resumes', 'सेव्ह केलेले रेझ्युमे']},
        {scope: '/jobs/', url: 'recommendedJobsUrl', aliases: ['recommended jobs', 'job recommendations', 'शिफारस केलेल्या नोकऱ्या']},
        {scope: '/jobs/', url: 'savedJobsUrl', aliases: ['saved jobs', 'bookmarked jobs', 'जतन केलेल्या नोकऱ्या']},
    ];

    const findFormAction = (formSelector, buttonSelector, message) => {
        const form = document.querySelector(formSelector);
        const externalButton = form?.id
            ? document.querySelector(`${buttonSelector}[form="${form.id}"]`)
            : null;
        const button = form && (form.querySelector(buttonSelector) || externalButton);
        if (!form || !button) return null;
        return {message, run: () => form.requestSubmit(button)};
    };

    const isCommandPhrase = command => [
        'open ', 'go to ', 'navigate to ', 'show ', 'take me to ',
        'खोलो ', 'खोल ', 'उघड ', 'उघडा ', 'दाखव ', 'दाखवा ',
        'logout', 'log out', 'submit ', 'finish ', 'complete ', 'mark lesson complete',
        'scroll to ', 'focus search', 'search ', 'search',
        'टेस्ट सबमिट', 'चाचणी सबमिट', 'मुलाखत पूर्ण करा', 'मूल्यांकन पूर्ण करा',
    ].some(prefix => command === prefix.trim() || command.startsWith(prefix));

    const sensitiveAction = command => {
        if (/\b(log ?out|logout)\b/.test(command) || containsAlias(command, ['लॉग आउट', 'बाहेर पडा'])) {
            return {message: 'Log out of CAREER AI?', run: () => window.location.assign(root.dataset.logoutUrl)};
        }
        if (containsAlias(command, ['submit test', 'submit aptitude test', 'finish aptitude', 'टेस्ट सबमिट', 'चाचणी सबमिट'])) {
            if (window.location.pathname.includes('/aptitude/attempt/')) {
                return findFormAction('#aptitude-attempt-form', 'button[value="finish"]', 'Submit this aptitude attempt?');
            }
        }
        if (containsAlias(command, ['finish interview', 'submit interview', 'फिनिश इंटरव्ह्यू', 'मुलाखत पूर्ण करा'])) {
            if (/\/mock-interviews\/\d+\/question\//.test(window.location.pathname)) {
                return findFormAction('#interview-answer-form', 'button[value="finish"]', 'Finish this mock interview?');
            }
        }
        if (containsAlias(command, ['submit assessment', 'finish assessment', 'असेसमेंट सबमिट', 'मूल्यांकन पूर्ण करा'])) {
            if (/\/technical\/assessments\/\d+\/question\//.test(window.location.pathname)) {
                return findFormAction('#assessment-question-form', 'button[value="finish"]', 'Submit this technical assessment?');
            }
        }
        if (containsAlias(command, ['complete lesson', 'mark lesson complete', 'धडा पूर्ण करा'])) {
            if (window.location.pathname.startsWith('/technical/courses/')) {
                return findFormAction('.tech-complete-form', 'button[type="submit"]', 'Mark this lesson complete?');
            }
        }
        return null;
    };

    const showConfirmation = action => {
        pendingAction = action;
        confirmMessage.textContent = action.message;
        confirmPanel.hidden = false;
        confirmYes.focus();
        setState('processing', 'Waiting for confirmation · no action taken yet');
    };

    const navigateTo = key => {
        const url = root.dataset[key];
        if (!url) {
            showError('That destination is unavailable on this page.');
            return;
        }
        window.location.assign(url);
    };

    const runNavigationCommand = rawCommand => {
        const command = normalize(rawCommand);
        if (!command) return false;
        const commandMode = isCommandPhrase(command)
            || mainDestinations.some(destination => destination.aliases.some(alias => normalize(alias) === command));
        if (!commandMode) return false;

        const action = sensitiveAction(command);
        if (action) {
            showConfirmation(action);
            return true;
        }
        if (containsAlias(command, ['scroll to top', 'go to top', 'वर जा', 'शीर्षावर जा'])) {
            window.scrollTo({
                top: 0,
                behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
            });
            setState('idle', 'Moved to the top of this page');
            return true;
        }
        if (containsAlias(command, ['scroll to bottom', 'go to bottom', 'खाली जा', 'तळाशी जा'])) {
            window.scrollTo({
                top: document.body.scrollHeight,
                behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
            });
            setState('idle', 'Moved to the bottom of this page');
            return true;
        }
        if (containsAlias(command, ['focus search', 'search', 'शोधा', 'शोध'])) {
            const search = document.querySelector('[aria-label="Search jobs and skills"], input[type="search"], input[name="q"]');
            if (search) {
                search.focus();
                setState('idle', 'Search field focused');
            } else {
                showError('There is no search field on this page.');
            }
            return true;
        }

        const pathname = window.location.pathname;
        const contextual = contextualDestinations.find(
            item => pathname.startsWith(item.scope) && containsAlias(command, item.aliases),
        );
        if (contextual) {
            navigateTo(contextual.url);
            return true;
        }
        const destination = mainDestinations.find(item => containsAlias(command, item.aliases));
        if (destination) {
            navigateTo(destination.url);
            return true;
        }
        return false;
    };

    const submitMessage = async (message, fromVoice = false) => {
        const normalized = normalize(message);
        if (runNavigationCommand(normalized)) return;
        updateTranscript(fromVoice ? message.trim() : '');
        await askTeacher(message, fromVoice);
    };

    startButton.addEventListener('click', startRecording);
    stopRecordingButton.addEventListener('click', stopRecording);

    textForm.addEventListener('submit', event => {
        event.preventDefault();
        const message = textInput.value.trim();
        if (!message || requestPending) return;
        textInput.value = '';
        errorBox.hidden = true;
        submitMessage(message);
    });

    pauseButton.addEventListener('click', async () => {
        if (!currentAudio) return;
        if (currentAudio.paused) await playCurrentAudio();
        else {
            currentAudio.pause();
            setSpeechControls(true, false);
            setState('idle', 'Speech paused · resume or replay when ready');
        }
    });

    replayButton.addEventListener('click', () => playCurrentAudio(true));

    muteButton.addEventListener('click', () => {
        if (!currentAudio) return;
        currentAudio.muted = !currentAudio.muted;
        const muted = currentAudio.muted;
        muteButton.setAttribute('aria-pressed', String(muted));
        muteButton.innerHTML = muted
            ? '<i class="fas fa-volume-high" aria-hidden="true"></i> Unmute'
            : '<i class="fas fa-volume-xmark" aria-hidden="true"></i> Mute';
    });

    stopSpeechButton.addEventListener('click', () => stopPlayback());

    toggle.addEventListener('click', () => {
        const opening = panel.hidden;
        panel.hidden = !opening;
        toggle.setAttribute('aria-expanded', String(opening));
        if (opening) startButton.focus();
    });

    closeButton.addEventListener('click', () => {
        stopRecording(true);
        panel.hidden = true;
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus();
    });

    confirmYes.addEventListener('click', () => {
        const action = pendingAction;
        pendingAction = null;
        confirmPanel.hidden = true;
        if (action) action.run();
    });

    confirmNo.addEventListener('click', () => {
        pendingAction = null;
        confirmPanel.hidden = true;
        setState('idle', 'Cancelled · no action taken');
        toggle.focus();
    });

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !panel.hidden && !confirmPanel.hidden) {
            pendingAction = null;
            confirmPanel.hidden = true;
            setState('idle', 'Cancelled · no action taken');
            toggle.focus();
        } else if (event.key === 'Escape' && !panel.hidden) {
            panel.hidden = true;
            toggle.setAttribute('aria-expanded', 'false');
            toggle.focus();
        }
    });

    window.addEventListener('pagehide', () => {
        stopRecording(true);
        releaseCurrentAudio();
    });

    const storedConversation = getConversation();
    if (storedConversation) {
        currentCourse = storedConversation.course;
        setState('idle', 'Follow-up context restored for this browser tab');
    } else {
        currentPageContext();
    }
})();
