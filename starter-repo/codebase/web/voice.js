/**
 * Trình phát giọng nói Text-to-Voice cho Bé Capy (Edge Neural TTS MP3 + fallback Web Speech API).
 * - Quản lý đơn kênh (single-channel): câu mới tự ngắt câu cũ, không bao giờ nói đè nhau.
 * - Hỗ trợ 3 chất giọng meme (chibi / bestie / bro) + chế độ clinical nghiêm túc bắt buộc cho BOSS ALERT.
 * - Tự bật hiệu ứng sóng âm trên bong bóng thoại Bé Capy khi đang phát tiếng.
 */
(function (global) {
  let enabled = true;
  let preset = "chibi";
  let currentAudio = null;
  let currentObjectUrl = null;
  let currentAbort = null;
  let speakSeq = 0;

  function setSpeakingUI(active, isClinical) {
    const bubble = document.querySelector("#capy-bubble");
    const stage = document.querySelector("#capy-stage-box");
    const wave = document.querySelector("#voice-wave-badge");
    if (bubble) bubble.classList.toggle("is-speaking", active && !isClinical);
    if (stage) stage.classList.toggle("is-speaking", active && !isClinical);
    if (wave) wave.hidden = !(active && !isClinical);
  }

  function stop() {
    speakSeq += 1;
    if (currentAbort) {
      try { currentAbort.abort(); } catch {}
      currentAbort = null;
    }
    if (currentAudio) {
      try {
        currentAudio.pause();
        currentAudio.currentTime = 0;
      } catch {}
      currentAudio = null;
    }
    if (currentObjectUrl) {
      try { URL.revokeObjectURL(currentObjectUrl); } catch {}
      currentObjectUrl = null;
    }
    if (global.speechSynthesis) {
      try { global.speechSynthesis.cancel(); } catch {}
    }
    setSpeakingUI(false, false);
  }

  let cachedVoices = [];
  function loadVoices() {
    if (!global.speechSynthesis) return [];
    cachedVoices = global.speechSynthesis.getVoices() || [];
    return cachedVoices;
  }
  if (global.speechSynthesis) {
    loadVoices();
    if (global.speechSynthesis.onvoiceschanged !== undefined) {
      global.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }

  function findBestVoice() {
    const voices = cachedVoices.length ? cachedVoices : loadVoices();
    if (!voices || !voices.length) return null;
    const vi = voices.find((v) => {
      const l = (v.lang || "").toLowerCase();
      const n = (v.name || "").toLowerCase();
      return l.startsWith("vi") || n.includes("vietnam") || n.includes("hoaimy") || n.includes("namminh");
    });
    return vi || null;
  }

  function fallbackBrowserSpeech(text, isClinical, mySeq) {
    if (!global.speechSynthesis || mySeq !== speakSeq) return;
    try {
      const clean = String(text || "")
        .replace(/\*\*(.+?)\*\*/g, "$1")
        .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu, " ")
        .slice(0, 360);
      if (!clean.trim()) return;
      const u = new SpeechSynthesisUtterance(clean);
      const best = findBestVoice();
      if (best) {
        u.voice = best;
        u.lang = best.lang || "vi-VN";
      } else {
        u.lang = "vi-VN";
      }
      u.pitch = isClinical ? 0.95 : (preset === "chibi" ? 1.35 : (preset === "bro" ? 0.9 : 1.05));
      u.rate = isClinical ? 1.0 : 1.12;
      u.onstart = () => {
        if (mySeq === speakSeq) setSpeakingUI(true, isClinical);
      };
      u.onend = u.onerror = () => {
        if (mySeq === speakSeq) setSpeakingUI(false, false);
      };
      if (global.speechSynthesis.paused) {
        global.speechSynthesis.resume();
      }
      global.speechSynthesis.speak(u);
    } catch {
      setSpeakingUI(false, false);
    }
  }

  async function speak(text, opts) {
    const options = opts || {};
    const forceClinical = Boolean(options.clinical);
    const forcePlay = Boolean(options.force);
    if (!text || (!enabled && !forcePlay && !forceClinical)) return;

    stop();
    const mySeq = speakSeq;
    const activePreset = forceClinical ? "clinical" : (options.preset || preset);
    const ctrl = new AbortController();
    currentAbort = ctrl;

    try {
      const res = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: String(text),
          preset: activePreset,
          clinical: forceClinical,
        }),
        signal: ctrl.signal,
      });

      if (mySeq !== speakSeq) return;
      if (!res.ok) {
        fallbackBrowserSpeech(text, forceClinical, mySeq);
        return;
      }

      const blob = await res.blob();
      if (mySeq !== speakSeq || !blob || blob.size < 100) return;

      const url = URL.createObjectURL(blob);
      currentObjectUrl = url;
      const audio = new Audio(url);
      currentAudio = audio;
      audio.volume = forceClinical ? 1.0 : 0.95;

      audio.onplay = () => {
        if (mySeq === speakSeq) setSpeakingUI(true, forceClinical);
      };
      audio.onended = audio.onerror = () => {
        if (mySeq === speakSeq) {
          setSpeakingUI(false, false);
          if (currentObjectUrl === url) {
            URL.revokeObjectURL(url);
            currentObjectUrl = null;
          }
          currentAudio = null;
        }
      };

      await audio.play();
    } catch (err) {
      if (err && err.name === "AbortError") return;
      if (mySeq === speakSeq) {
        fallbackBrowserSpeech(text, forceClinical, mySeq);
      }
    }
  }

  function setPreset(next) {
    if (next === "chibi" || next === "bestie" || next === "bro") {
      preset = next;
    }
    return preset;
  }

  function getPreset() {
    return preset;
  }

  function toggleEnabled() {
    enabled = !enabled;
    if (!enabled) stop();
    return enabled;
  }

  function isEnabled() {
    return enabled;
  }

  global.VoiceFX = { speak, stop, setPreset, getPreset, toggleEnabled, isEnabled };
})(window);
