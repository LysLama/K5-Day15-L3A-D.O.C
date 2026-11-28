/**
 * Bộ tổng hợp âm thanh hiệu ứng 2D bằng Web Audio API (0 file mp3, tự resume theo Autoplay Policy).
 */
(function (global) {
  let ctx = null;
  let muted = false;

  function ensureCtx() {
    if (muted) return null;
    if (!ctx) {
      const AC = global.AudioContext || global.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }
    return ctx;
  }

  function tone(freq, startOffset, duration, type, volume, endFreq) {
    const c = ensureCtx();
    if (!c) return;
    const now = c.currentTime + startOffset;
    const osc = c.createOscillator();
    const gain = c.createGain();
    osc.type = type || "sine";
    osc.frequency.setValueAtTime(freq, now);
    if (endFreq) {
      osc.frequency.exponentialRampToValueAtTime(endFreq, now + duration);
    }
    gain.gain.setValueAtTime(volume || 0.12, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
    osc.connect(gain);
    gain.connect(c.destination);
    osc.start(now);
    osc.stop(now + duration + 0.02);
  }

  const SoundFX = {
    isMuted() {
      return muted;
    },
    toggleMute() {
      muted = !muted;
      return muted;
    },
    poke() {
      tone(440, 0, 0.08, "sine", 0.14, 620);
      tone(620, 0.06, 0.07, "triangle", 0.1, 520);
    },
    eat() {
      tone(320, 0, 0.08, "triangle", 0.15, 220);
      tone(480, 0.09, 0.1, "triangle", 0.14, 640);
    },
    heal() {
      tone(523.25, 0, 0.14, "triangle", 0.13);
      tone(659.25, 0.09, 0.14, "triangle", 0.13);
      tone(783.99, 0.18, 0.22, "triangle", 0.14);
    },
    waterDrop() {
      tone(380, 0, 0.09, "sine", 0.13, 740);
    },
    draft() {
      tone(420, 0, 0.12, "sine", 0.11, 520);
      tone(520, 0.12, 0.14, "sine", 0.11, 460);
    },
    bossAlert() {
      tone(880, 0, 0.16, "square", 0.09);
      tone(660, 0.19, 0.16, "square", 0.09);
      tone(880, 0.38, 0.22, "square", 0.09);
    }
  };

  global.SoundFX = SoundFX;
})(window);
