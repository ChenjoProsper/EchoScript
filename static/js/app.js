
"use strict";

// =========================================
// EchoScript - Application principale
// =========================================

// Éléments HTML
const home = document.getElementById("home");
const workspace = document.getElementById("workspace");

const liveModeBtn = document.getElementById("liveModeBtn");
const fileModeBtn = document.getElementById("fileModeBtn");
const backBtn = document.getElementById("backBtn");

const workspaceTitle = document.getElementById("workspaceTitle");
const languageSelect = document.getElementById("languageSelect");

const liveControls = document.getElementById("liveControls");
const fileControls = document.getElementById("fileControls");

const startBtn = document.getElementById("startBtn");
const pauseBtn = document.getElementById("pauseBtn");
const stopBtn = document.getElementById("stopBtn");

const audioFileInput = document.getElementById("audioFile");
const transcribeFileBtn = document.getElementById("transcribeFileBtn");

const transcriptText = document.getElementById("transcriptText");
const statusElement = document.getElementById("status");

const copyBtn = document.getElementById("copyBtn");
const downloadBtn = document.getElementById("downloadBtn");

const visualizer = document.getElementById("visualizer");

// Bouton de changement de thème
const header = document.querySelector(".header");
const themeToggleBtn = document.createElement("button");

themeToggleBtn.type = "button";
themeToggleBtn.className = "theme-toggle";
themeToggleBtn.addEventListener("click", toggleTheme);

if (header) {
    header.appendChild(themeToggleBtn);
}

// État de l'application
let currentMode = null;

let mediaStream = null;
let mediaRecorder = null;
let socket = null;

let audioContext = null;
let analyser = null;
let animationFrame = null;

let finalTranscript = "";
let interimTranscript = "";

let isStarting = false;
let isStopping = false;
let isPaused = false;
let isTranscribingFile = false;

// =========================================
// Thème clair / sombre
// =========================================

function applyTheme(theme) {
    const selectedTheme = theme === "dark" ? "dark" : "light";

    document.documentElement.dataset.theme = selectedTheme;

    const isDark = selectedTheme === "dark";

    themeToggleBtn.textContent = isDark
        ? "☀️ Thème clair"
        : "🌙 Thème sombre";

    themeToggleBtn.setAttribute(
        "aria-label",
        isDark ? "Activer le thème clair" : "Activer le thème sombre"
    );

    themeToggleBtn.setAttribute("aria-pressed", String(isDark));

    try {
        localStorage.setItem("echoscript-theme", selectedTheme);
    } catch (error) {
        console.warn("Impossible de mémoriser le thème :", error);
    }
}

function toggleTheme() {
    const currentTheme =
        document.documentElement.dataset.theme || "light";

    applyTheme(currentTheme === "dark" ? "light" : "dark");
}

function initializeTheme() {
    let savedTheme = null;

    try {
        savedTheme = localStorage.getItem("echoscript-theme");
    } catch (error) {
        console.warn("Impossible de lire le thème mémorisé :", error);
    }

    const systemPrefersDark =
        window.matchMedia &&
        window.matchMedia("(prefers-color-scheme: dark)").matches;

    applyTheme(savedTheme || (systemPrefersDark ? "dark" : "light"));
}

// =========================================
// Fonctions générales
// =========================================

function setStatus(message, type = "normal") {
    statusElement.textContent = message;
    statusElement.className = "";

    if (type === "error") {
        statusElement.classList.add("error");
    } else if (type === "success") {
        statusElement.classList.add("success");
    }
}

function resetTranscript() {
    finalTranscript = "";
    interimTranscript = "";
    transcriptText.value = "";
}

function updateTranscript() {
    transcriptText.value = [finalTranscript, interimTranscript]
        .filter(Boolean)
        .join(" ");
}

function hasTranscript() {
    return transcriptText.value.trim().length > 0;
}

function confirmNewSession(
    message = "Une transcription est déjà présente. Voulez-vous la remplacer ?"
) {
    if (!hasTranscript()) {
        return true;
    }

    return window.confirm(message);
}

function isRecordingActive() {
    return (
        isStarting ||
        isStopping ||
        (mediaRecorder && mediaRecorder.state !== "inactive")
    );
}

// =========================================
// Navigation entre les modes
// =========================================

function selectMode(mode) {
    if (isRecordingActive() || isTranscribingFile) {
        setStatus(
            "Arrêtez l'opération en cours avant de changer de mode.",
            "error"
        );
        return;
    }

    // Le texte existant est conservé lors du changement de mode.
    // Sa suppression sera confirmée au démarrage d'une nouvelle session.
    currentMode = mode;

    home.hidden = true;
    workspace.hidden = false;

    if (mode === "live") {
        workspaceTitle.textContent = "Transcription en direct";
        liveControls.hidden = false;
        fileControls.hidden = true;
        setStatus("Prêt à utiliser le microphone.");
    } else {
        workspaceTitle.textContent = "Transcription audio";
        liveControls.hidden = true;
        fileControls.hidden = false;
        setStatus("Sélectionnez un fichier audio.");
    }
}

function goHome() {
    if (isRecordingActive() || isTranscribingFile) {
        setStatus(
            "Terminez l'opération en cours avant de revenir à l'accueil.",
            "error"
        );
        return;
    }

    currentMode = null;
    workspace.hidden = true;
    home.hidden = false;
    setStatus("En attente...");
}

liveModeBtn.addEventListener("click", () => {
    selectMode("live");
});

fileModeBtn.addEventListener("click", () => {
    selectMode("file");
});

backBtn.addEventListener("click", goHome);

// =========================================
// Connexion WebSocket
// =========================================

function createWebSocketUrl(language) {
    const protocol =
        window.location.protocol === "https:" ? "wss:" : "ws:";

    return `${protocol}//${window.location.host}/ws/audio?language=${encodeURIComponent(language)}`;
}

function connectWebSocket(language) {
    return new Promise((resolve, reject) => {
        const ws = new WebSocket(createWebSocketUrl(language));
        let settled = false;

        // Évite de laisser le démarrage bloqué si le serveur ne répond pas.
        const connectionTimeout = window.setTimeout(() => {
            if (settled) return;

            settled = true;
            ws.close();

            reject(
                new Error(
                    "Le serveur ne répond pas. Réessayez dans quelques instants."
                )
            );
        }, 10000);

        ws.onopen = () => {
            if (settled) return;

            settled = true;
            window.clearTimeout(connectionTimeout);
            socket = ws;

            resolve(ws);
        };

        ws.onerror = () => {
            if (!settled) {
                settled = true;
                window.clearTimeout(connectionTimeout);

                try {
                    ws.close();
                } catch (error) {
                    console.warn(
                        "Fermeture du WebSocket impossible :",
                        error
                    );
                }

                reject(
                    new Error("Impossible de se connecter au serveur.")
                );
            }
        };

        ws.onclose = () => {
            if (!settled) {
                settled = true;
                window.clearTimeout(connectionTimeout);

                reject(
                    new Error(
                        "La connexion au serveur a été interrompue."
                    )
                );

                return;
            }

            handleUnexpectedSocketClose(ws);
        };

        ws.onmessage = (event) => {
            handleWebSocketMessage(event);
        };
    });
}

async function handleUnexpectedSocketClose(closedSocket) {
    // Ignorer les fermetures normales déclenchées par Arrêter
    // ou par le nettoyage d'un démarrage qui a échoué.
    if (socket !== closedSocket || isStopping || isStarting) {
        return;
    }

    socket = null;

    setStatus(
        "La connexion au serveur a été interrompue. L'enregistrement a été arrêté.",
        "error"
    );

    const recorder = mediaRecorder;

    if (recorder && recorder.state !== "inactive") {
        await new Promise((resolve) => {
            recorder.addEventListener("stop", resolve, { once: true });

            try {
                recorder.stop();
            } catch (error) {
                console.error(
                    "Impossible d'arrêter MediaRecorder :",
                    error
                );
                resolve();
            }
        });
    }

    await releaseAudioResources();

    startBtn.disabled = false;
    pauseBtn.disabled = true;
    stopBtn.disabled = true;
}

function handleWebSocketMessage(event) {
    let data;

    try {
        data = JSON.parse(event.data);
    } catch {
        console.error("Message WebSocket invalide :", event.data);
        return;
    }

    if (data.type === "transcript") {
        const text = (data.text || "").trim();

        if (!text) return;

        if (data.is_final) {
            finalTranscript = [finalTranscript, text]
                .filter(Boolean)
                .join(" ");

            interimTranscript = "";
        } else {
            interimTranscript = text;
        }

        updateTranscript();
        return;
    }

    if (data.type === "error") {
        setStatus(
            data.message || "Erreur pendant la transcription.",
            "error"
        );
        return;
    }

    if (data.type === "completed") {
        setStatus("Transcription terminée.", "success");
    }
}

// =========================================
// Visualiseur audio
// =========================================

async function startVisualizer(stream) {
    stopVisualizer();

    try {
        const AudioContextClass =
            window.AudioContext || window.webkitAudioContext;

        if (!AudioContextClass) {
            return;
        }

        audioContext = new AudioContextClass();

        if (audioContext.state === "suspended") {
            await audioContext.resume();
        }

        const source = audioContext.createMediaStreamSource(stream);

        analyser = audioContext.createAnalyser();
        analyser.fftSize = 64;

        source.connect(analyser);

        const bars = visualizer.querySelectorAll("span");
        const dataArray = new Uint8Array(analyser.frequencyBinCount);

        visualizer.classList.add("active");

        function draw() {
            if (!analyser) return;

            analyser.getByteFrequencyData(dataArray);

            bars.forEach((bar, index) => {
                const value = dataArray[index * 2] || 0;
                const scale = Math.max(0.5, value / 45);

                bar.style.transform = `scaleY(${scale})`;
            });

            animationFrame = requestAnimationFrame(draw);
        }

        draw();

    } catch (error) {
        console.error("Erreur du visualiseur :", error);
    }
}

function stopVisualizer() {
    if (animationFrame !== null) {
        cancelAnimationFrame(animationFrame);
        animationFrame = null;
    }

    visualizer.classList.remove("active");

    visualizer.querySelectorAll("span").forEach((bar) => {
        bar.style.transform = "scaleY(0.5)";
    });

    analyser = null;

    if (audioContext) {
        const context = audioContext;
        audioContext = null;

        if (context.state !== "closed") {
            context.close().catch((error) => {
                console.error(
                    "Erreur fermeture AudioContext :",
                    error
                );
            });
        }
    }
}

// =========================================
// Démarrage de la transcription en direct
// =========================================

async function startRecording() {
    if (currentMode !== "live" || isStarting || isRecordingActive()) {
        return;
    }

    // Si un texte existe, demander confirmation avant de le remplacer.
    if (!confirmNewSession(
        "Une transcription existe déjà dans la zone de texte.\n\n" +
        "Voulez-vous l'effacer pour commencer une nouvelle transcription en direct ?"
    )) {
        return;
    }

    if (
        !navigator.mediaDevices ||
        !navigator.mediaDevices.getUserMedia
    ) {
        setStatus(
            "Votre navigateur ne permet pas l'accès au microphone. Utilisez HTTPS ou localhost.",
            "error"
        );
        return;
    }

    if (!window.MediaRecorder) {
        setStatus(
            "Votre navigateur ne prend pas en charge l'enregistrement audio.",
            "error"
        );
        return;
    }

    isStarting = true;

    startBtn.disabled = true;
    pauseBtn.disabled = true;
    stopBtn.disabled = true;

    try {
        setStatus("Demande d'accès au microphone...");

        mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            }
        });

        const language = languageSelect.value;

        setStatus("Connexion au service de transcription...");

        const ws = await connectWebSocket(language);

        if (ws.readyState !== WebSocket.OPEN) {
            throw new Error(
                "La connexion au serveur n'est plus disponible."
            );
        }

        const preferredMimeTypes = [
            "audio/webm;codecs=opus",
            "audio/webm",
            "audio/ogg;codecs=opus"
        ];

        let mimeType = "";

        for (const type of preferredMimeTypes) {
            if (MediaRecorder.isTypeSupported(type)) {
                mimeType = type;
                break;
            }
        }

        mediaRecorder = mimeType
            ? new MediaRecorder(mediaStream, { mimeType })
            : new MediaRecorder(mediaStream);

        mediaRecorder.ondataavailable = (event) => {
            if (
                event.data &&
                event.data.size > 0 &&
                socket &&
                socket.readyState === WebSocket.OPEN
            ) {
                socket.send(event.data);
            }
        };

        mediaRecorder.onerror = (event) => {
            console.error("Erreur MediaRecorder :", event.error);

            setStatus(
                "Une erreur est survenue pendant l'enregistrement.",
                "error"
            );
        };

        // On efface l'ancien texte uniquement lorsque le microphone
        // et le WebSocket sont prêts, juste avant le nouvel enregistrement.
        resetTranscript();

        mediaRecorder.start(250);

        isPaused = false;

        startBtn.disabled = true;
        pauseBtn.disabled = false;
        stopBtn.disabled = false;

        setStatus("Transcription en cours...", "success");

        await startVisualizer(mediaStream);

    } catch (error) {
        console.error("Erreur démarrage :", error);

        const message = error.name === "NotAllowedError"
            ? "Accès au microphone refusé. Autorisez le microphone dans votre navigateur."
            : error.message || "Impossible de démarrer la transcription.";

        setStatus(message, "error");

        await releaseAudioResources();

        if (socket && socket.readyState !== WebSocket.CLOSED) {
            socket.close();
        }

        socket = null;

        startBtn.disabled = false;
        pauseBtn.disabled = true;
        stopBtn.disabled = true;

    } finally {
        isStarting = false;
    }
}

// =========================================
// Pause et reprise
// =========================================

function togglePause() {
    if (
        !mediaRecorder ||
        mediaRecorder.state === "inactive" ||
        isStopping
    ) {
        return;
    }

    if (!isPaused) {
        if (mediaRecorder.state === "recording") {
            mediaRecorder.pause();
            isPaused = true;

            pauseBtn.textContent = "Reprendre";

            stopVisualizer();

            setStatus("Transcription en pause.");
        }
    } else {
        if (mediaRecorder.state === "paused") {
            mediaRecorder.resume();
            isPaused = false;

            pauseBtn.textContent = "Pause";

            if (mediaStream) {
                startVisualizer(mediaStream);
            }

            setStatus("Transcription reprise.", "success");
        }
    }
}

// =========================================
// Libération des ressources audio
// =========================================

async function releaseAudioResources() {
    stopVisualizer();

    if (mediaStream) {
        mediaStream.getTracks().forEach((track) => track.stop());
        mediaStream = null;
    }

    mediaRecorder = null;
    isPaused = false;

    pauseBtn.textContent = "Pause";
}

// =========================================
// Arrêt de la transcription
// =========================================

async function stopRecording() {
    if (isStopping || isStarting) {
        return;
    }

    if (!mediaRecorder) {
        return;
    }

    isStopping = true;

    stopBtn.disabled = true;
    pauseBtn.disabled = true;

    try {
        const recorder = mediaRecorder;

        if (recorder.state !== "inactive") {
            await new Promise((resolve) => {
                recorder.addEventListener(
                    "stop",
                    resolve,
                    { once: true }
                );

                recorder.stop();
            });
        }

        // Laisse le temps au dernier bloc audio d'être envoyé.
        await new Promise((resolve) => setTimeout(resolve, 300));

        if (socket && socket.readyState === WebSocket.OPEN) {
            socket.close();
        }

        socket = null;

        await releaseAudioResources();

        startBtn.disabled = false;
        pauseBtn.disabled = true;
        stopBtn.disabled = true;

        setStatus("Enregistrement arrêté.", "success");

    } catch (error) {
        console.error("Erreur pendant l'arrêt :", error);

        setStatus(
            "Une erreur est survenue pendant l'arrêt.",
            "error"
        );

        // Même en cas d'erreur, libérer le microphone
        // et réactiver les contrôles.
        await releaseAudioResources();

        if (socket && socket.readyState !== WebSocket.CLOSED) {
            socket.close();
        }

        socket = null;

    } finally {
        isStopping = false;

        startBtn.disabled = false;
        pauseBtn.disabled = true;
        stopBtn.disabled = true;
    }
}

startBtn.addEventListener("click", startRecording);
pauseBtn.addEventListener("click", togglePause);
stopBtn.addEventListener("click", stopRecording);

// =========================================
// Transcription d'un fichier audio
// =========================================

const MAX_AUDIO_SIZE = 20 * 1024 * 1024;

async function transcribeFile() {
    if (currentMode !== "file" || isTranscribingFile) {
        return;
    }

    const audioFile = audioFileInput.files[0];

    if (!audioFile) {
        setStatus("Veuillez sélectionner un fichier audio.", "error");
        return;
    }

    if (audioFile.size === 0) {
        setStatus("Le fichier sélectionné est vide.", "error");
        return;
    }

    if (audioFile.size > MAX_AUDIO_SIZE) {
        setStatus("Le fichier ne doit pas dépasser 20 Mo.", "error");
        return;
    }

    if (!confirmNewSession()) {
        return;
    }

    isTranscribingFile = true;

    transcribeFileBtn.disabled = true;
    audioFileInput.disabled = true;

    setStatus("Envoi du fichier et transcription en cours...");

    try {
        const formData = new FormData();

        // Le nom doit correspondre au paramètre FastAPI.
        formData.append("audio_file", audioFile);

        const response = await fetch("/transcriptions/audio", {
            method: "POST",
            body: formData
        });

        let data;

        try {
            data = await response.json();
        } catch {
            throw new Error(
                "Le serveur a retourné une réponse invalide."
            );
        }

        if (!response.ok) {
            const detail =
                data.detail || "La transcription a échoué.";

            throw new Error(detail);
        }

        const text =
            data.transcription?.text ??
            data.text ??
            "";

        if (!text.trim()) {
            throw new Error(
                "Aucun texte n'a été retourné par le serveur."
            );
        }

        finalTranscript = text.trim();
        interimTranscript = "";

        transcriptText.value = finalTranscript;

        setStatus(
            "Fichier transcrit avec succès.",
            "success"
        );

    } catch (error) {
        console.error(
            "Erreur transcription fichier :",
            error
        );

        setStatus(
            error.message || "Impossible de transcrire le fichier.",
            "error"
        );

    } finally {
        isTranscribingFile = false;

        transcribeFileBtn.disabled = false;
        audioFileInput.disabled = false;
    }
}

transcribeFileBtn.addEventListener("click", transcribeFile);

// =========================================
// Copier la transcription
// =========================================

async function copyTranscript() {
    const text = transcriptText.value.trim();

    if (!text) {
        setStatus("Aucun texte à copier.", "error");
        return;
    }

    try {
        await navigator.clipboard.writeText(text);

        setStatus(
            "Transcription copiée dans le presse-papiers.",
            "success"
        );

    } catch (error) {
        console.error("Erreur copie :", error);

        // Solution de secours pour les navigateurs anciens.
        transcriptText.focus();
        transcriptText.select();

        try {
            const copied = document.execCommand("copy");

            if (!copied) {
                throw new Error("Copie impossible.");
            }

            setStatus("Transcription copiée.", "success");

        } catch {
            setStatus(
                "Impossible de copier automatiquement le texte.",
                "error"
            );
        }
    }
}

copyBtn.addEventListener("click", copyTranscript);

// =========================================
// Télécharger la transcription
// =========================================

function downloadTranscript() {
    const text = transcriptText.value.trim();

    if (!text) {
        setStatus(
            "Aucun texte à télécharger.",
            "error"
        );
        return;
    }

    const blob = new Blob([text], {
        type: "text/plain;charset=utf-8"
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "echoscript-transcription.txt";

    document.body.appendChild(link);
    link.click();
    link.remove();

    // Laisser au navigateur le temps de commencer le téléchargement.
    window.setTimeout(() => {
        URL.revokeObjectURL(url);
    }, 1000);

    setStatus(
        "Fichier texte téléchargé.",
        "success"
    );
}

downloadBtn.addEventListener("click", downloadTranscript);

// =========================================
// Initialisation
// =========================================

function initializeApp() {
    initializeTheme();

    home.hidden = false;
    workspace.hidden = true;

    liveControls.hidden = false;
    fileControls.hidden = true;

    startBtn.disabled = false;
    pauseBtn.disabled = true;
    stopBtn.disabled = true;

    setStatus("En attente...");
}

initializeApp();
