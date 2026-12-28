"use strict";

(() => {
  const state = {
    languages: ["Spanish", "English", "French", "Portuguese", "Italian"],
    voices: [],
    selectedAudioBlob: null,
    selectedAudioName: "",
    mediaRecorder: null,
    recordingChunks: [],
    previewUrl: null,
    lastAudioUrl: "",
  };

  // Elements
  const statusDot = document.getElementById("status-dot");
  const statusText = document.getElementById("status-text");
  const feedbackBanner = document.getElementById("feedback-banner");

  const tabClone = document.getElementById("tab-clone");
  const tabSynthesize = document.getElementById("tab-synthesize");
  const panelClone = document.getElementById("panel-clone");
  const panelSynthesize = document.getElementById("panel-synthesize");

  const cloneForm = document.getElementById("clone-form");
  const voiceNameInput = document.getElementById("voice-name");
  const voiceLabelInput = document.getElementById("voice-label");
  const cloneLangSelect = document.getElementById("clone-language");
  const voiceFileInput = document.getElementById("voice-file");
  const filePickerLabel = document.getElementById("file-picker-label");
  const recordBtn = document.getElementById("record-btn");
  const audioSourceStatus = document.getElementById("audio-source-status");
  const clonePreview = document.getElementById("clone-preview");
  const cloneSubmit = document.getElementById("clone-submit");

  const transcriptBox = document.getElementById("transcript-box");
  const transcriptVoiceId = document.getElementById("transcript-voice-id");
  const transcriptText = document.getElementById("transcript-text");

  const voicesCount = document.getElementById("voices-count");
  const voicesList = document.getElementById("voices-list");
  const voicesEmpty = document.getElementById("voices-empty");

  const synthForm = document.getElementById("synth-form");
  const synthVoiceSelect = document.getElementById("synth-voice");
  const synthLangSelect = document.getElementById("synth-language");
  const synthText = document.getElementById("synth-text");
  const charCounter = document.getElementById("char-counter");
  const synthSubmit = document.getElementById("synth-submit");

  const synthResultCard = document.getElementById("synth-result-card");
  const synthMetaTag = document.getElementById("synth-meta-tag");
  const synthAudio = document.getElementById("synth-audio");
  const downloadBtn = document.getElementById("download-btn");
  const shareBtn = document.getElementById("share-btn");

  function showFeedback(message, kind = "success") {
    feedbackBanner.textContent = message;
    feedbackBanner.className = `feedback-banner is-${kind}`;
    feedbackBanner.hidden = false;
  }

  function clearFeedback() {
    feedbackBanner.hidden = true;
    feedbackBanner.textContent = "";
  }

  function switchTab(target) {
    clearFeedback();
    const isClone = target === "clone";
    tabClone.classList.toggle("is-active", isClone);
    tabClone.setAttribute("aria-selected", String(isClone));
    panelClone.hidden = !isClone;

    tabSynthesize.classList.toggle("is-active", !isClone);
    tabSynthesize.setAttribute("aria-selected", String(!isClone));
    panelSynthesize.hidden = isClone;
  }

  function setPreviewBlob(blob, filename) {
    if (state.previewUrl) {
      URL.revokeObjectURL(state.previewUrl);
      state.previewUrl = null;
    }
    state.selectedAudioBlob = blob;
    state.selectedAudioName = filename;
    state.previewUrl = URL.createObjectURL(blob);
    clonePreview.src = state.previewUrl;
    clonePreview.hidden = false;
    const kb = (blob.size / 1024).toFixed(1);
    audioSourceStatus.textContent = `${filename} · ${kb} KB`;
  }

  async function fetchHealth() {
    try {
      const resp = await fetch("/api/health");
      if (!resp.ok) throw new Error("health unavailable");
      const data = await resp.json();
      const modeLabel = data.mode === "mock" ? "Mock" : "Real";
      statusText.textContent = `${modeLabel} · ${data.device}`;
      statusDot.classList.remove("is-ok", "is-mock");
      statusDot.classList.add(data.mode === "mock" ? "is-mock" : "is-ok");
    } catch {
      statusText.textContent = "offline";
    }
  }

  function populateLanguageSelects(languages) {
    state.languages = languages;

    // Clone select keeps "auto" option first
    while (cloneLangSelect.options.length > 1) {
      cloneLangSelect.remove(1);
    }
    for (const lang of languages) {
      const opt = document.createElement("option");
      opt.value = lang;
      opt.textContent = lang;
      cloneLangSelect.appendChild(opt);
    }

    // Synth select
    const previousSynth = synthLangSelect.value;
    synthLangSelect.replaceChildren();
    for (const lang of languages) {
      const opt = document.createElement("option");
      opt.value = lang;
      opt.textContent = lang;
      synthLangSelect.appendChild(opt);
    }
    if (previousSynth && languages.includes(previousSynth)) {
      synthLangSelect.value = previousSynth;
    }
  }

  async function fetchLanguages() {
    try {
      const resp = await fetch("/api/v1/voices/languages");
      if (!resp.ok) return;
      const data = await resp.json();
      if (Array.isArray(data.languages) && data.languages.length > 0) {
        populateLanguageSelects(data.languages);
      }
    } catch {
      populateLanguageSelects(state.languages);
    }
  }

  function renderVoices() {
    voicesList.replaceChildren();
    const count = state.voices.length;
    voicesCount.textContent = count === 1 ? "1 voz" : `${count} voces`;
    voicesEmpty.hidden = count > 0;

    // Update synth voice dropdown
    const previousSelection = synthVoiceSelect.value;
    synthVoiceSelect.replaceChildren();
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = count > 0 ? "Selecciona una voz…" : "Primero clona una voz";
    synthVoiceSelect.appendChild(placeholder);

    for (const voice of state.voices) {
      const opt = document.createElement("option");
      opt.value = voice.name;
      opt.textContent = `${voice.label || voice.name} (${voice.name})`;
      synthVoiceSelect.appendChild(opt);

      const item = document.createElement("article");
      item.className = "voice-item";

      const top = document.createElement("div");
      top.className = "voice-item-top";

      const info = document.createElement("div");
      info.className = "voice-item-info";

      const labelEl = document.createElement("span");
      labelEl.className = "voice-label";
      labelEl.textContent = voice.label || voice.name;

      const metaEl = document.createElement("span");
      metaEl.className = "voice-meta";
      metaEl.textContent = `${voice.name} · ${voice.language}`;

      info.appendChild(labelEl);
      info.appendChild(metaEl);

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-danger";
      delBtn.textContent = "Eliminar";
      delBtn.addEventListener("click", () => handleDeleteVoice(voice.name));

      top.appendChild(info);
      top.appendChild(delBtn);
      item.appendChild(top);

      if (voice.transcript) {
        const transcriptEl = document.createElement("p");
        transcriptEl.className = "voice-transcript";
        transcriptEl.textContent = voice.transcript;
        item.appendChild(transcriptEl);
      }

      voicesList.appendChild(item);
    }

    if (previousSelection && state.voices.some((v) => v.name === previousSelection)) {
      synthVoiceSelect.value = previousSelection;
    } else if (state.voices.length === 1) {
      synthVoiceSelect.value = state.voices[0].name;
    }
  }

  async function fetchVoices() {
    try {
      const resp = await fetch("/api/v1/voices");
      if (!resp.ok) throw new Error("No se pudieron cargar las voces.");
      const data = await resp.json();
      state.voices = Array.isArray(data.voices) ? data.voices : [];
      renderVoices();
    } catch (err) {
      showFeedback(err.message || "Error al cargar voces.", "error");
    }
  }

  async function handleDeleteVoice(name) {
    try {
      const resp = await fetch(`/api/v1/voices/${encodeURIComponent(name)}`, {
        method: "DELETE",
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || "No se pudo eliminar la voz.");
      }
      showFeedback(`Voz "${name}" eliminada.`, "success");
      await fetchVoices();
    } catch (err) {
      showFeedback(err.message || "Error al eliminar voz.", "error");
    }
  }

  async function toggleRecording() {
    if (state.mediaRecorder && state.mediaRecorder.state === "recording") {
      state.mediaRecorder.stop();
      return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showFeedback("Tu navegador no soporta grabación de audio.", "error");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
      const recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);

      state.recordingChunks = [];
      state.mediaRecorder = recorder;

      recorder.addEventListener("dataavailable", (event) => {
        if (event.data && event.data.size > 0) {
          state.recordingChunks.push(event.data);
        }
      });

      recorder.addEventListener("stop", () => {
        const recordedType = recorder.mimeType || "audio/webm";
        const ext = recordedType.includes("ogg") ? "ogg" : "webm";
        const blob = new Blob(state.recordingChunks, { type: recordedType });
        setPreviewBlob(blob, `recording.${ext}`);
        filePickerLabel.textContent = "Cambiar archivo";
        recordBtn.textContent = "● Grabar";
        recordBtn.classList.remove("is-recording");
        for (const track of stream.getTracks()) {
          track.stop();
        }
      });

      recorder.start();
      recordBtn.textContent = "■ Detener";
      recordBtn.classList.add("is-recording");
      audioSourceStatus.textContent = "Grabando…";
    } catch {
      showFeedback("Permiso de micrófono denegado o no disponible.", "error");
    }
  }

  async function handleCloneSubmit(event) {
    event.preventDefault();
    clearFeedback();

    const name = voiceNameInput.value.trim();
    const label = voiceLabelInput.value.trim();
    const language = cloneLangSelect.value || "auto";

    if (!name || !/^[a-zA-Z0-9_-]{1,64}$/.test(name)) {
      showFeedback("Ingresa un ID válido (1-64 caracteres: letras, números, _ o -).", "error");
      voiceNameInput.focus();
      return;
    }

    if (!state.selectedAudioBlob) {
      showFeedback("Selecciona un archivo de audio o graba una muestra primero.", "error");
      return;
    }

    const formData = new FormData();
    formData.append("name", name);
    formData.append("label", label || name);
    formData.append("language", language);
    formData.append("file", state.selectedAudioBlob, state.selectedAudioName || "sample.wav");

    cloneSubmit.disabled = true;
    cloneSubmit.textContent = "Clonando…";

    try {
      const resp = await fetch("/api/v1/voices/clone", {
        method: "POST",
        body: formData,
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        throw new Error(data.detail || "No se pudo clonar la voz.");
      }

      transcriptVoiceId.textContent = data.name;
      transcriptText.textContent = data.transcript || "(sin transcripción)";
      transcriptBox.hidden = false;

      showFeedback(`Voz "${data.label || data.name}" clonada y guardada.`, "success");
      voiceNameInput.value = "";
      voiceLabelInput.value = "";
      voiceFileInput.value = "";
      filePickerLabel.textContent = "Seleccionar archivo";
      state.selectedAudioBlob = null;
      state.selectedAudioName = "";
      clonePreview.hidden = true;
      audioSourceStatus.textContent = "Sin audio seleccionado";

      await fetchVoices();
      synthVoiceSelect.value = data.name;
    } catch (err) {
      showFeedback(err.message || "Error al clonar voz.", "error");
    } finally {
      cloneSubmit.disabled = false;
      cloneSubmit.textContent = "Clonar y Guardar Voz";
    }
  }

  async function handleSynthSubmit(event) {
    event.preventDefault();
    clearFeedback();

    const voiceName = synthVoiceSelect.value;
    const language = synthLangSelect.value;
    const text = synthText.value.trim();

    if (!voiceName) {
      showFeedback("Selecciona una voz clonada para sintetizar.", "error");
      return;
    }
    if (!text) {
      showFeedback("Escribe el texto que deseas sintetizar.", "error");
      return;
    }

    synthSubmit.disabled = true;
    synthSubmit.textContent = "Generando…";

    try {
      const resp = await fetch("/api/v1/synthesis", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ voice_name: voiceName, text, language }),
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        throw new Error(data.detail || "No se pudo generar el audio.");
      }

      state.lastAudioUrl = `${window.location.origin}${data.audio_url}`;
      synthAudio.src = data.audio_url;
      downloadBtn.href = data.download_url;
      downloadBtn.setAttribute("download", `${data.voice_name}-${data.audio_id.slice(0, 8)}.wav`);
      synthMetaTag.textContent = `${data.voice_name} · ${data.language}`;
      synthResultCard.hidden = false;
      showFeedback("Audio sintetizado listo para reproducir, descargar o compartir.", "success");
    } catch (err) {
      showFeedback(err.message || "Error al sintetizar audio.", "error");
    } finally {
      synthSubmit.disabled = false;
      synthSubmit.textContent = "Generar Audio";
    }
  }

  async function handleShare() {
    if (!state.lastAudioUrl) return;
    if (navigator.share) {
      try {
        await navigator.share({
          title: "Qwen3 Voice Studio",
          text: "Audio sintetizado con Qwen3 Voice Cloning Studio",
          url: state.lastAudioUrl,
        });
        return;
      } catch {
        // User canceled or Web Share unavailable; fall through to clipboard
      }
    }

    try {
      await navigator.clipboard.writeText(state.lastAudioUrl);
      showFeedback("Enlace de audio copiado al portapapeles.", "success");
    } catch {
      showFeedback(`Enlace listo: ${state.lastAudioUrl}`, "success");
    }
  }

  // Event bindings
  tabClone.addEventListener("click", () => switchTab("clone"));
  tabSynthesize.addEventListener("click", () => switchTab("synthesize"));

  voiceFileInput.addEventListener("change", () => {
    const file = voiceFileInput.files && voiceFileInput.files[0];
    if (!file) return;
    setPreviewBlob(file, file.name);
    filePickerLabel.textContent = "Cambiar archivo";
  });

  recordBtn.addEventListener("click", toggleRecording);
  cloneForm.addEventListener("submit", handleCloneSubmit);
  synthForm.addEventListener("submit", handleSynthSubmit);
  shareBtn.addEventListener("click", handleShare);

  synthText.addEventListener("input", () => {
    charCounter.textContent = `${synthText.value.length} / 2000`;
  });

  // Boot
  fetchHealth();
  fetchLanguages();
  fetchVoices();
})();
