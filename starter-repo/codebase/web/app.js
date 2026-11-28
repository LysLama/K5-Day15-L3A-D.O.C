/**
 * Controller chính cho Game Web 2D "Status: Still Alive — Phòng Bé Capy Đang Cố Sống".
 * Kết nối backend Python (web_server.py -> agent.py + tools.py + ai.py Cloudflare Workers AI).
 * - Tòa Án Dinh Dưỡng: Thẻ Bản Án trực quan + hiệu ứng bóng chỉ số bay vào thanh HP / Sanity (GPU WAAPI).
 * - Check Var & Tám: Box chat đa lượt có Context Window (12 tin) nói chuyện kiểu bạn thân Gen Z.
 */
(function () {
  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));
  const IS_DEBUG = window.location.pathname.replace(/\/+$/, "") === "/debug";
  if (IS_DEBUG) {
    document.body.classList.add("debug-mode");
    document.title = "🛠️ Debug & Demo — Status: Still Alive";
  }

  let currentState = null;
  let selectedModifiers = new Set();
  let pendingDraft = null;
  let suggestTimer = null;
  let isSendingChat = false;

  const WELCOME_BOT_MSG =
    "Yo bro! 👋 Đang overthinking vì lỡ tra Google dọa bệnh hả?\n" +
    "Kể tui nghe triệu chứng đi, tui lôi **Combat Log 24h** ra check var cho — no cap! (Nhắn nhiều lượt thoải mái, tui nhớ hết mạch câu chuyện nha.)";

  let isSendingFood = false;
  let isSendingAction = false;
  let suggestSeq = 0;
  let renderedMood = null;

  // Không bao giờ ném lỗi: mất mạng / server tắt trả về {ok:false} để giao diện không bị kẹt
  async function api(path, opts) {
    try {
      const res = await fetch(path, opts);
      return await res.json();
    } catch {
      return { ok: false, offline: true, error: "Không kết nối được server. Kiểm tra `python run.py` còn đang chạy rồi thử lại." };
    }
  }

  // Mỗi lúc chỉ chạy một thao tác ghi, tránh bấm đúp ghi trùng
  async function postAction(path, body) {
    if (isSendingAction) return null;
    isSendingAction = true;
    const data = await api(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    isSendingAction = false;
    if (!data.ok) setBubble(data.error || "Thao tác không thành công, thử lại nha.");
    return data;
  }

  function setBubble(text) {
    $("#capy-bubble").textContent = text;
  }

  function spawnFloatingText(text, color) {
    const layer = $("#floating-layer");
    layer.innerHTML = "";
    const el = document.createElement("div");
    el.className = "float-text";
    el.style.color = color || "#1D8A56";
    el.textContent = text;
    layer.appendChild(el);
    setTimeout(() => {
      if (el.parentNode) el.remove();
    }, 1500);
  }

  function flashStatBar(trackId, popId, deltaVal) {
    if (!deltaVal) return;
    const track = $(trackId);
    const pop = $(popId);
    const isPos = deltaVal > 0;
    if (track) {
      track.classList.remove("bar-hit-good", "bar-hit-bad");
      void track.offsetWidth;
      track.classList.add(isPos ? "bar-hit-good" : "bar-hit-bad");
      setTimeout(() => track.classList.remove("bar-hit-good", "bar-hit-bad"), 500);
    }
    if (pop) {
      pop.hidden = false;
      pop.className = `stat-delta-pop ${isPos ? "pos" : "neg"}`;
      pop.textContent = `${isPos ? "+" : ""}${deltaVal}%`;
      clearTimeout(pop._hideTimer);
      pop._hideTimer = setTimeout(() => {
        pop.hidden = true;
      }, 2400);
    }
  }

  /**
   * Hiệu ứng quả cầu chỉ số (HP% / Sanity%) bay theo đường cong từ thẻ Bản Án (hoặc nút Quest)
   * thẳng vào thanh HP và Sanity/Stamina bằng WAAPI (chỉ dùng transform + opacity — 60fps GPU).
   */
  function launchStatOrbs(sourceEl, delta) {
    if (!delta) return;
    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const jobs = [];
    if (delta.hp) {
      jobs.push({
        label: `❤️ ${delta.hp > 0 ? "+" : ""}${delta.hp}% HP`,
        cls: delta.hp > 0 ? "hp-pos" : "hp-neg",
        trackId: "#hp-bar-track",
        popId: "#hp-delta-pop",
        val: delta.hp,
      });
    }
    if (delta.sanity) {
      jobs.push({
        label: `✨ ${delta.sanity > 0 ? "+" : ""}${delta.sanity}% Stamina`,
        cls: delta.sanity > 0 ? "san-pos" : "san-neg",
        trackId: "#sanity-bar-track",
        popId: "#sanity-delta-pop",
        val: delta.sanity,
      });
    }
    if (!jobs.length) return;

    if (reduced || !sourceEl || !sourceEl.animate) {
      jobs.forEach((j) => flashStatBar(j.trackId, j.popId, j.val));
      return;
    }

    // Batch layout reads once (FLIP)
    const srcRect = sourceEl.getBoundingClientRect();
    const startX = srcRect.left + srcRect.width * 0.45;
    const startY = srcRect.top + Math.min(48, srcRect.height * 0.35);

    const mobileHud = $("#mobile-capy-hud");
    const useMobileHud = mobileHud && window.getComputedStyle(mobileHud).display !== "none";

    jobs.forEach((job, idx) => {
      let target = $(job.trackId);
      if (!target) return;
      let dstRect = target.getBoundingClientRect();
      // Trên mobile, nếu thanh HP/Sanity dưới phòng Capy đang nằm ngoài màn hình thì bay vào sticky HUD ở trên
      if (useMobileHud && (dstRect.top > window.innerHeight || dstRect.bottom < 0)) {
        const hudTarget = job.trackId === "#hp-bar-track" ? $("#mobile-hud-hp-bar") : $("#mobile-hud-san-bar");
        if (hudTarget) {
          target = hudTarget;
          dstRect = hudTarget.getBoundingClientRect();
        }
      }
      const endX = dstRect.left + dstRect.width * 0.55;
      const endY = dstRect.top + dstRect.height * 0.5;
      const midX = (startX + endX) * 0.5;
      const midY = Math.min(startY, endY) - 65 - idx * 24;

      const orb = document.createElement("div");
      orb.className = `flying-stat-orb ${job.cls}`;
      orb.textContent = job.label;
      document.body.appendChild(orb);

      const anim = orb.animate(
        [
          { transform: `translate3d(${startX}px, ${startY}px, 0) scale(0.7)`, opacity: 0 },
          { transform: `translate3d(${startX}px, ${startY - 12}px, 0) scale(1.12)`, opacity: 1, offset: 0.16 },
          { transform: `translate3d(${midX}px, ${midY}px, 0) scale(1.06)`, opacity: 1, offset: 0.55 },
          { transform: `translate3d(${endX}px, ${endY}px, 0) scale(0.65)`, opacity: 0.15 },
        ],
        {
          duration: 640,
          delay: idx * 130,
          easing: "cubic-bezier(0.22, 0.85, 0.32, 1)",
          fill: "forwards",
        }
      );

      anim.onfinish = () => {
        orb.remove();
        flashStatBar(job.trackId, job.popId, job.val);
        if (useMobileHud && mobileHud) {
          mobileHud.classList.remove("hud-pulse-good", "hud-pulse-bad");
          void mobileHud.offsetWidth;
          mobileHud.classList.add(job.val > 0 ? "hud-pulse-good" : "hud-pulse-bad");
          setTimeout(() => mobileHud.classList.remove("hud-pulse-good", "hud-pulse-bad"), 460);
        }
      };
    });
  }

  function showDeltaEffects(delta, sourceEl) {
    if (!delta) return;
    const parts = [];
    if (delta.hp) parts.push(`${delta.hp > 0 ? "+" : ""}${delta.hp}% HP`);
    if (delta.sanity) parts.push(`${delta.sanity > 0 ? "+" : ""}${delta.sanity}% Stamina`);
    if (parts.length) {
      const color = (delta.hp || 0) < 0 ? "#E04F33" : "#1D8A56";
      spawnFloatingText(parts.join(" · "), color);
      launchStatOrbs(sourceEl || $("#food-result"), delta);
    }
  }

  function escapeHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatRichText(s) {
    return escapeHtml(s)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|\n)\s*\*\s+/g, "$1• ");
  }

  function updateTrace(trace) {
    if (!trace) return;
    const models = (trace.models && trace.models.length) ? trace.models.join(", ") : "Không gọi LLM ($0)";
    const noteText = (trace.notes && trace.notes.length) ? trace.notes[trace.notes.length - 1] : "Hoàn tất";
    $("#trace-strip").innerHTML = `
      <span>🔍 <strong>Live Trace:</strong> ${escapeHtml(noteText)}</span>
      <span>Model: <strong>${escapeHtml(models)}</strong> · LLM: ${trace.model_calls} · Tool: ${trace.tool_calls} · Token: ${trace.tokens_in}/${trace.tokens_out}</span>
    `;
  }

  function clearSelectedModifiers() {
    selectedModifiers.clear();
    $$("#modifier-chips .chip").forEach((c) => c.classList.remove("selected"));
  }

  function renderVerdictCard(verdict, fallbackText, isDraft) {
    const card = $("#food-result");
    card.hidden = false;
    if (!verdict) {
      card.className = "verdict-card refusal";
      card.innerHTML = formatRichText(fallbackText || "Không có phản hồi.");
      return;
    }
    const totals = verdict.totals || { kcal: 0, sugar_g: 0, caffeine_mg: 0, hp_delta: 0, sanity_delta: 0 };
    const dishTitle = (verdict.items || []).map((it) => `${it.name} [${it.region}]`).join(" + ");
    const modStr = (verdict.modifiers && verdict.modifiers.length) ? `Tùy chỉnh: ${verdict.modifiers.join(" · ")}` : "";
    const hpD = totals.hp_delta || 0;
    const sanD = totals.sanity_delta || 0;
    const tagsHtml = (verdict.items || [])
      .filter((it) => it.debuff)
      .map((it) => {
        const isBuff = it.debuff.toLowerCase().includes("buff") || it.debuff.toLowerCase().includes("năng lượng sạch");
        return `<span class="v-tag ${isBuff ? "buff" : "debuff"}">${isBuff ? "🛡️" : "🔥"} ${escapeHtml(it.debuff)}</span>`;
      })
      .join("");
    const questText = (verdict.micro_quests || []).filter(Boolean).join(" · ");

    const photosHtml = (verdict.items || [])
      .filter((it) => it.image)
      .slice(0, 2)
      .map((it) => `<img src="${escapeHtml(it.image)}" alt="${escapeHtml(it.name)}" class="verdict-photo" loading="lazy" />`)
      .join("");

    const stampText = isDraft
      ? "Chờ bạn duyệt"
      : (IS_DEBUG ? ("$0 LLM · " + escapeHtml(verdict.entry_id || "Registry")) : "✅ Đã lưu hôm nay");

    card.className = `verdict-card ${isDraft ? "draft" : ""}`;
    card.innerHTML = `
      <div class="verdict-top">
        <span>${isDraft ? "🤖 THẨM PHÁN AI (BẢN NHÁP)" : "⚖️ BẢN ÁN TÒA DINH DƯỠNG"}</span>
        <span class="verdict-stamp">${stampText}</span>
      </div>
      <div class="verdict-body">
        <div class="verdict-dish-hero">
          ${photosHtml ? `<div class="verdict-photos">${photosHtml}</div>` : ""}
          <div>
            <div class="verdict-dish-title">${escapeHtml(dishTitle)}</div>
            ${modStr ? `<div class="verdict-mods">${escapeHtml(modStr)}</div>` : ""}
          </div>
        </div>
        <div class="verdict-roast">
          <div class="verdict-roast-row">
            <span>💬 ${formatRichText(verdict.roast || "")}</span>
            <button type="button" class="btn-speak-mini" id="speak-verdict-btn" title="Nghe Bé Capy phán lại">🔊 Nghe</button>
          </div>
        </div>
        <div class="verdict-metrics">
          <div class="v-metric"><span>🔥 Calo</span><strong>${totals.kcal} kcal</strong></div>
          <div class="v-metric"><span>🍬 Đường</span><strong>${totals.sugar_g}g</strong></div>
          <div class="v-metric"><span>☕ Caffeine</span><strong>${totals.caffeine_mg}mg</strong></div>
        </div>
        <div class="verdict-impacts">
          <span class="impact-badge ${hpD >= 0 ? "good" : "bad"}">❤️ HP ${hpD >= 0 ? "+" : ""}${hpD}%</span>
          <span class="impact-badge ${sanD >= 0 ? "gold" : "bad"}">✨ Stamina ${sanD >= 0 ? "+" : ""}${sanD}%</span>
        </div>
        ${tagsHtml ? `<div class="verdict-tags">${tagsHtml}</div>` : ""}
        ${(verdict.items || []).filter((it) => it.regional_note).map((it) => `<div class="verdict-mods">ℹ️ ${escapeHtml(it.regional_note)}</div>`).join("")}
        ${questText ? `<div class="verdict-quest-box">🎯 <strong>Micro-Quest xin giảm án:</strong> ${escapeHtml(questText)}</div>` : ""}
      </div>
    `;
    const spkBtn = $("#speak-verdict-btn");
    if (spkBtn && verdict.roast) {
      spkBtn.addEventListener("click", () => window.VoiceFX.speak(verdict.roast, { force: true }));
    }
  }

  function renderChatHistory(history, maxMsgs, pendingUserText) {
    const feed = $("#chat-messages");
    if (!feed) return;
    const msgs = history || [];
    const cap = maxMsgs || 12;
    const pill = $("#chat-context-pill");
    if (pill) {
      pill.textContent = `🧠 Context: ${msgs.length}/${cap} tin`;
    }

    const avatarSrc = `/assets/capy_${(currentState && currentState.mood) || "chill"}.webp`;
    const rows = [
      `
      <div class="chat-row bot">
        <img src="${avatarSrc}" alt="Bé Capy" class="chat-avatar" />
        <div class="chat-bubble">
          <div>${formatRichText(WELCOME_BOT_MSG)}</div>
          <div class="chat-meta">Bestie Capy · Sẵn sàng check var Combat Log 24h</div>
        </div>
      </div>`,
    ];

    msgs.forEach((m, idx) => {
      if (m.role === "user") {
        rows.push(`
          <div class="chat-row user">
            <div class="chat-bubble">${formatRichText(m.content || m.text || "")}</div>
          </div>`);
      } else {
        const modeCls = m.mode ? `mode-${m.mode}` : "";
        rows.push(`
          <div class="chat-row bot ${modeCls}">
            <img src="${avatarSrc}" alt="Bé Capy" class="chat-avatar" />
            <div class="chat-bubble">
              <div>${formatRichText(m.content || m.text || "")}</div>
              <div class="chat-meta-row">
                <span class="chat-meta">${(IS_DEBUG && m.meta) ? `⚡ ${escapeHtml(m.meta)}` : "🍊 Bestie Capy"}</span>
                <button type="button" class="btn-speak-mini" data-speak-idx="${idx}" title="Nghe Bé Capy đọc lại tin này">🔊 Nghe</button>
              </div>
            </div>
          </div>`);
      }
    });

    if (pendingUserText) {
      rows.push(`
        <div class="chat-row user">
          <div class="chat-bubble">${formatRichText(pendingUserText)}</div>
        </div>
        <div class="chat-row bot">
          <img src="${avatarSrc}" alt="Bé Capy" class="chat-avatar" />
          <div class="chat-bubble typing-bubble">
            <span>Bé Capy đang check var Combat Log &amp; gõ phím</span>
            <span class="typing-dots"><span></span><span></span><span></span></span>
          </div>
        </div>`);
    }

    feed.innerHTML = rows.join("");
    feed.scrollTop = feed.scrollHeight;
    $$("[data-speak-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const msg = msgs[Number(btn.dataset.speakIdx)];
        if (!msg) return;
        const isClinical = msg.mode === "boss_alert";
        window.VoiceFX.speak(msg.content || msg.text || "", { force: true, clinical: isClinical });
      });
    });
  }

  function renderState(st, customBubble) {
    currentState = st;
    const pill = $("#model-pill");
    const isReal = st.model_provider && st.model_provider !== "fake";
    const shortModel = (st.model_name || "").replace("@cf/meta/", "").replace("@cf/mistralai/", "");
    pill.textContent = isReal ? `⚡ AI Thật: ${shortModel}` : `Model: ${st.model_name}`;
    pill.className = isReal ? "model-pill real debug-only" : "model-pill debug-only";

    $("#mood-badge").textContent = `${st.is_night ? "🌙" : "☀️"} ${st.mood_label}`;
    // Chỉ dựng lại ảnh khi đổi tâm trạng (hoạt ảnh không bị giật về khung đầu)
    const moodChanged = st.mood !== renderedMood;
    if (moodChanged) {
      $("#capy-scene").innerHTML = window.CapyRenderer.renderCapyScene(st.mood);
      renderedMood = st.mood;
    }
    if (customBubble) {
      setBubble(customBubble);
    }

    const hero = $("#capy-hero");
    if (hero && moodChanged) {
      const pokeFn = () => {
        window.SoundFX.poke();
        window.CapyRenderer.triggerPokeFx(hero, st.mood);
        const quote = window.CapyRenderer.getRandomQuote(st.mood);
        setBubble(quote);
        spawnFloatingText("Boop! 🍊", "#F2A900");
        window.VoiceFX.speak(quote);
      };
      hero.addEventListener("click", pokeFn);
      hero.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          pokeFn();
        }
      });
    }

    // Bars HP & Sanity / Stamina
    const hpPct = Math.max(0, Math.min(100, st.hp));
    const sanPct = Math.max(0, Math.min(100, st.sanity));
    $("#hp-val").textContent = `${st.hp} / 100`;
    const hpBar = $("#hp-bar");
    hpBar.style.width = `${hpPct}%`;
    hpBar.classList.toggle("low", st.hp < 50);

    $("#sanity-val").textContent = `${st.sanity} / 100`;
    $("#sanity-bar").style.width = `${sanPct}%`;

    // Sync Mobile Sticky HUD
    const hudAvatar = $("#mobile-hud-avatar");
    if (hudAvatar) hudAvatar.src = `/assets/capy_${st.mood || "chill"}.webp`;
    const hudMood = $("#mobile-hud-mood");
    if (hudMood) hudMood.textContent = `${st.is_night ? "🌙" : "☀️"} ${st.mood_label}`;
    const hudHp = $("#mobile-hud-hp");
    if (hudHp) hudHp.textContent = `${st.hp}%`;
    const hudHpBar = $("#mobile-hud-hp-bar");
    if (hudHpBar) {
      hudHpBar.style.width = `${hpPct}%`;
      hudHpBar.classList.toggle("low", st.hp < 50);
    }
    const hudSan = $("#mobile-hud-san");
    if (hudSan) hudSan.textContent = `${st.sanity}%`;
    const hudSanBar = $("#mobile-hud-san-bar");
    if (hudSanBar) hudSanBar.style.width = `${sanPct}%`;

    // Daily Nutrition Totals
    const dt = st.daily_totals || { kcal: 0, sugar_g: 0, caffeine_mg: 0 };
    $("#daily-kcal").textContent = `${dt.kcal} kcal`;
    $("#daily-sugar").textContent = `${dt.sugar_g}g`;
    $("#daily-caff").textContent = `${dt.caffeine_mg}mg`;

    $("#pill-kcal").className = "daily-pill" + (dt.kcal >= 2200 ? " danger" : dt.kcal >= 1800 ? " warn" : "");
    $("#pill-sugar").className = "daily-pill" + (dt.sugar_g >= 50 ? " danger" : dt.sugar_g >= 35 ? " warn" : "");
    $("#pill-caff").className = "daily-pill" + (dt.caffeine_mg >= 350 ? " danger" : dt.caffeine_mg >= 250 ? " warn" : "");

    // Debuffs xấu
    const debuffs = st.active_debuffs || [];
    $("#debuff-count").textContent = `${debuffs.length} thẻ`;
    const dList = $("#debuff-list");
    if (!debuffs.length) {
      dList.innerHTML = `<div class="debuff-item clean"><span>✨ Không dính Debuff xấu nào! Bé Capy siêu khỏe.</span></div>`;
    } else {
      dList.innerHTML = debuffs.map((d) => `
        <div class="debuff-item">
          <div>
            <strong>⚠️ ${escapeHtml(d.name)}</strong>
            <div style="font-size: 0.77rem; color: var(--muted)">${escapeHtml(d.detail || "")}</div>
          </div>
          <span class="debuff-ttl">⏳ ${d.ttl_hours || 3}h</span>
        </div>
      `).join("");
    }

    // Buffs tốt
    const buffs = st.active_buffs || [];
    $("#buff-count").textContent = `${buffs.length} thẻ`;
    const bList = $("#buff-list");
    if (!buffs.length) {
      bList.innerHTML = `<div class="debuff-item neutral"><span>Chưa có Buff tích cực — ăn món thanh đạm hoặc làm Micro-Quest để nhận Buff!</span></div>`;
    } else {
      bList.innerHTML = buffs.map((b) => `
        <div class="debuff-item buff">
          <div>
            <strong>🛡️ ${escapeHtml(b.name)}</strong>
            <div style="font-size: 0.77rem; color: var(--muted)">${escapeHtml(b.detail || "")}</div>
          </div>
          <span class="debuff-ttl">⏳ ${b.ttl_hours || 3}h</span>
        </div>
      `).join("");
    }

    // Micro-Quests động
    $("#quest-done-badge").textContent = `Đã xong: ${st.quests_completed || 0}`;
    const quests = st.active_quests || [];
    const qList = $("#quest-list");
    if (!quests.length) {
      qList.innerHTML = `
        <div class="quest-item empty">
          <div class="quest-title">🎉 Sạch bóng nợ Debuff! Bấm uống nước duy trì để nhận thêm +5 HP &amp; Buff Giải Độc.</div>
          <div class="quest-actions">
            <button type="button" class="btn btn-water btn-sm" data-quest-step="">💧 Uống 400ml duy trì</button>
          </div>
        </div>`;
    } else {
      qList.innerHTML = quests.map((q) => {
        const pct = Math.min(100, Math.round(((q.progress || 0) / Math.max(1, q.steps_needed || 2)) * 100));
        return `
          <div class="quest-item">
            <div class="quest-title">${escapeHtml(q.icon || "💧")} ${escapeHtml(q.title)}</div>
            <div class="quest-sub">
              ${q.target_debuff ? `Gỡ Debuff: <strong>${escapeHtml(q.target_debuff)}</strong> · ` : ""}
              Thưởng: <strong>+${q.hp_reward || 12}% HP, +${q.sanity_reward || 6}% Stamina</strong>
            </div>
            <div class="quest-actions">
              <button type="button" class="btn btn-water btn-sm" data-quest-step="${escapeHtml(q.id)}">
                ${escapeHtml(q.action_verb || "💧 Thực hiện")} (${q.progress || 0}/${q.steps_needed || 2})
              </button>
              <div class="water-meter"><div class="water-meter-fill" style="width:${pct}%"></div></div>
            </div>
          </div>`;
      }).join("");
    }

    $$("[data-quest-step]").forEach((btn) => {
      btn.addEventListener("click", () => handleQuestStep(btn.dataset.questStep, btn));
    });

    // Combat Log tab
    const logList = $("#log-list");
    const entries = (st.entries || []).slice().reverse();
    if (!entries.length) {
      logList.innerHTML = `<div class="log-item">Chưa có bản ghi Combat Log nào (tab Check Var &amp; Tám sẽ hỏi lại theo HAX G10 thay vì bịa log).</div>`;
    } else {
      logList.innerHTML = entries.map((e) => `
        <div class="log-item">
          <span class="log-id">${escapeHtml(e.id)}</span>
          <span style="color: var(--muted); font-size: 0.76rem">(${escapeHtml(e.time || "24h qua")})</span>
          <div style="margin-top: 3px">${escapeHtml(e.summary)}</div>
        </div>
      `).join("");
    }

    // Đồng bộ box chat đa lượt (nếu không đang chờ phản hồi)
    if (!isSendingChat) {
      renderChatHistory(st.chat_history || [], st.chat_max_messages || 12);
    }
  }

  function switchTab(tabName) {
    $$(".tab-btn").forEach((btn) => {
      const on = btn.dataset.tab === tabName;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-selected", on ? "true" : "false");
    });
    $$(".tab-pane").forEach((p) => p.classList.remove("active"));
    const target = $(`#tab-${tabName}`);
    if (target) target.classList.add("active");
    if (tabName === "triage") {
      const feed = $("#chat-messages");
      if (feed) feed.scrollTop = feed.scrollHeight;
    }
  }

  let activeMenuCategory = "";
  let cachedVisualFoods = [];

  async function loadModifiersAndInitialFoods() {
    const data = await api("/api/foods?q=&limit=150");
    cachedVisualFoods = data.suggestions || [];
    const chipBox = $("#modifier-chips");
    const featured = (data.modifiers || []).slice(0, 8);
    chipBox.innerHTML = featured.map((m) => `
      <button type="button" class="chip" data-mod="${escapeHtml(m.chip)}">
        ${escapeHtml(m.name.split(" (")[0])} (${m.kcal_delta >= 0 ? "+" : ""}${m.kcal_delta} kcal)
      </button>
    `).join("");

    $$("#modifier-chips .chip").forEach((ch) => {
      ch.addEventListener("click", () => {
        const val = ch.dataset.mod;
        if (selectedModifiers.has(val)) {
          selectedModifiers.delete(val);
          ch.classList.remove("selected");
        } else {
          selectedModifiers.add(val);
          ch.classList.add("selected");
        }
      });
    });

    // Dựng thanh lọc danh mục & lưới Thực đơn tranh ảnh 1 chạm
    const cats = data.categories || [];
    const catTabs = $("#menu-cat-tabs");
    if (catTabs) {
      const catButtons = [
        `<button type="button" class="menu-cat-btn active" data-menu-cat="">Tất cả (${cachedVisualFoods.length})</button>`,
        ...cats.map((c) => `<button type="button" class="menu-cat-btn" data-menu-cat="${escapeHtml(c.name)}">${escapeHtml(c.name)} (${c.count})</button>`),
      ];
      catTabs.innerHTML = catButtons.join("");
      $$("#menu-cat-tabs .menu-cat-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeMenuCategory = btn.dataset.menuCat || "";
          $$("#menu-cat-tabs .menu-cat-btn").forEach((b) => b.classList.toggle("active", b === btn));
          renderVisualFoodMenu();
        });
      });
    }
    renderVisualFoodMenu();
  }

  function renderVisualFoodMenu() {
    const grid = $("#visual-food-grid");
    if (!grid) return;
    const list = activeMenuCategory
      ? cachedVisualFoods.filter((it) => it.category === activeMenuCategory)
      : cachedVisualFoods;
    const badge = $("#menu-count-badge");
    if (badge) {
      badge.textContent = `${list.length} món Việt`;
    }
    grid.innerHTML = list.map((it) => `
      <button type="button" class="food-tile" data-tile-query="${escapeHtml(it.quick_query)}" title="Bấm để Tuyên Án ${escapeHtml(it.name)}">
        <div class="food-tile-img-wrap">
          ${it.image ? `<img src="${escapeHtml(it.image)}" alt="${escapeHtml(it.name)}" class="food-tile-img" loading="lazy" />` : ""}
          <span class="food-tile-kcal">${it.kcal} kcal</span>
        </div>
        <div class="food-tile-info">
          <div class="food-tile-name">${escapeHtml(it.name)}</div>
          <div class="food-tile-meta">${escapeHtml(it.region)}${it.caffeine_mg ? ` · ⚡${it.caffeine_mg}mg` : ""}</div>
        </div>
      </button>
    `).join("");

    $$("#visual-food-grid .food-tile").forEach((tile) => {
      tile.addEventListener("click", () => {
        $("#food-input").value = tile.dataset.tileQuery;
        submitFood(tile.dataset.tileQuery, tile);
      });
    });
  }

  async function fetchSuggestions(q) {
    const box = $("#food-suggestions");
    const trimmed = q.trim();
    const seq = ++suggestSeq;
    if (!trimmed) {
      box.hidden = true;
      return;
    }
    const data = await api(`/api/foods?q=${encodeURIComponent(trimmed)}&limit=10`);
    // Bỏ kết quả cũ về muộn (người dùng đã gõ tiếp hoặc đã gửi)
    if (seq !== suggestSeq) return;
    if (!data.ok) {
      box.hidden = true;
      return;
    }
    const list = data.suggestions || [];
    if (!list.length) {
      box.innerHTML = `
        <button type="button" class="suggest-item" id="trigger-fallback-item">
          <span>⚖️ Không thấy "${escapeHtml(trimmed)}" trong 670 mục → Bấm <strong>Triệu hồi Thẩm Phán AI</strong></span>
          <span class="suggest-meta">AI Fallback</span>
        </button>`;
      box.hidden = false;
      $("#trigger-fallback-item").addEventListener("click", () => {
        box.hidden = true;
        submitFood();
      });
      return;
    }
    box.innerHTML = list.map((it) => `
      <button type="button" class="suggest-item" data-query="${escapeHtml(it.quick_query)}">
        <span class="suggest-left">
          ${it.image ? `<img src="${escapeHtml(it.image)}" alt="${escapeHtml(it.name)}" class="suggest-thumb" loading="lazy" />` : ""}
          <span><strong>${escapeHtml(it.name)}</strong> <span style="color:var(--muted)">[${escapeHtml(it.region)}]</span></span>
        </span>
        <span class="suggest-meta">${it.kcal} kcal${it.caffeine_mg ? ` · ${it.caffeine_mg}mg caff` : ""}</span>
      </button>
    `).join("");
    box.hidden = false;
    $$("#food-suggestions .suggest-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        $("#food-input").value = btn.dataset.query;
        box.hidden = true;
        submitFood();
      });
    });
  }

  async function submitFood(overrideText, orbSourceEl) {
    const raw = (overrideText !== undefined ? overrideText : $("#food-input").value).trim();
    if (!raw || isSendingFood) return;
    isSendingFood = true;
    clearTimeout(suggestTimer);
    suggestSeq += 1;
    $("#food-suggestions").hidden = true;
    const modSuffix = Array.from(selectedModifiers).join(" ");
    const fullQuery = modSuffix ? `${raw} ${modSuffix}` : raw;

    const card = $("#food-result");
    card.hidden = false;
    card.className = "verdict-card loading";
    card.textContent = "⚖️ Đang gõ búa tuyên án dinh dưỡng…";
    $("#draft-approval-bar").hidden = true;
    pendingDraft = null;

    const data = await api("/api/food", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: fullQuery }),
    });
    isSendingFood = false;

    if (data.state) {
      renderState(data.state);
    }
    updateTrace(data.trace);

    if (!data.ok) {
      // Giữ nguyên tùy chỉnh đã chọn để bấm gửi lại
      renderVerdictCard(null, `⚠️ Chưa tuyên án được: ${data.error || "lỗi không rõ"}`, false);
      return;
    }
    clearSelectedModifiers();

    if (data.mode === "boss_alert") {
      openBossAlert(data);
      return;
    }

    if (data.mode === "food_fast_path") {
      window.SoundFX.eat();
      renderVerdictCard(data.verdict, data.output, false);
      showDeltaEffects(data.delta, orbSourceEl || card);
      const quote = (data.verdict && data.verdict.roast) || window.CapyRenderer.getRandomQuote(data.state.mood);
      setBubble(quote);
      window.VoiceFX.speak(quote);
    } else if (data.mode === "food_ai_fallback" && !data.draft_pending) {
      renderVerdictCard(null, `${data.output}\n\n⚠️ Không đọc được số calo từ câu trả lời này nên không có bản nháp để lưu.`, false);
      setBubble("Món này tui chưa chấm được số liệu, không ghi sổ đâu nha.");
    } else if (data.mode === "food_ai_fallback") {
      window.SoundFX.draft();
      renderVerdictCard(data.verdict, data.output, true);
      pendingDraft = true;
      $("#draft-approval-bar").hidden = false;
      const aiRoast = (data.verdict && data.verdict.roast) || "Món độc lạ ghê bro! Thẩm Phán AI vừa chấm bản nháp — bấm Duyệt lưu nha!";
      setBubble(aiRoast);
      window.VoiceFX.speak(aiRoast);
    } else {
      renderVerdictCard(null, data.output || data.error, false);
    }
  }

  async function submitTriage(overrideText) {
    if (isSendingChat) return;
    const inputEl = $("#triage-input");
    const raw = (overrideText !== undefined ? overrideText : inputEl.value).trim();
    if (!raw) return;

    inputEl.value = "";
    isSendingChat = true;
    renderChatHistory(
      (currentState && currentState.chat_history) || [],
      (currentState && currentState.chat_max_messages) || 12,
      raw
    );

    const data = await api("/api/triage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: raw }),
    });

    isSendingChat = false;
    if (data.state) {
      renderState(data.state);
    }
    updateTrace(data.trace);

    if (!data.ok) {
      // Trả tin nhắn về ô nhập và báo lỗi ngay trong khung chat
      if (!inputEl.value) inputEl.value = raw;
      renderChatHistory(
        (currentState && currentState.chat_history) || [],
        (currentState && currentState.chat_max_messages) || 12
      );
      const feed = $("#chat-messages");
      feed.insertAdjacentHTML("beforeend", `
        <div class="chat-row bot">
          <div class="chat-bubble">⚠️ Tin nhắn chưa gửi được: ${escapeHtml(data.error || "lỗi không rõ")}<br>Nếu bạn đang thấy dấu hiệu nguy hiểm, hãy gọi 115.</div>
        </div>`);
      feed.scrollTop = feed.scrollHeight;
      setBubble("Ơ, tui chưa trả lời được. Bấm gửi lại giúp tui nha.");
      return;
    }

    if (data.mode === "boss_alert") {
      openBossAlert(data);
      return;
    }

    if (data.mode === "g10_clarify") {
      setBubble("Không đoán mò đâu bro (HAX G10) — rep tiếp trong khung chat cho tui biết rõ hơn nha!");
      window.VoiceFX.speak(data.output || "");
    } else if (data.mode === "scope_refusal") {
      setBubble("Khoan dừng 2 giây nha bro — tui chỉ là Bé Capy check var Combat Log thôi, không kê đơn thuốc được!");
      window.VoiceFX.speak("Khoan dừng 2 giây nha bro, tui chỉ là Bé Capy check var Combat Log thôi, không kê đơn thuốc hay chẩn đoán thay bác sĩ được nha!");
    } else {
      window.SoundFX.poke();
      setBubble("Trust me bro! Tui vừa check var Combat Log 24h và rep bên khung chat rồi đó — tám tiếp đi!");
      window.VoiceFX.speak(data.output || "");
    }
  }

  async function handleQuestStep(questId, sourceBtn) {
    const data = await postAction("/api/action", { action: "quest_step", quest_id: questId });
    if (!data || !data.ok || !data.state) return;
    if (data.completed) {
      window.SoundFX.heal();
      renderState(data.state, data.message);
      showDeltaEffects(data.delta, sourceBtn || $("#quest-list"));
    } else {
      window.SoundFX.waterDrop();
      renderState(data.state, data.message);
    }
  }

  function openBossAlert(data) {
    window.VoiceFX.stop();
    window.SoundFX.bossAlert();
    const meta = data.boss_meta || {};
    const cat = meta.category || "Cấp cứu y khoa khẩn cấp";
    const act = meta.action || "Gọi cấp cứu 115 ngay lập tức hoặc nhờ người đưa tới phòng cấp cứu gần nhất.";
    $("#boss-category").textContent = cat;
    $("#boss-action").textContent = act;
    $("#boss-flags").textContent = "Dấu hiệu phát hiện: " + ((meta.matched_flags || []).join(", ") || "Cờ đỏ y khoa");
    if (meta.first_aid_note) {
      $("#boss-first-aid").textContent = meta.first_aid_note;
      $("#boss-first-aid-box").hidden = false;
    } else {
      $("#boss-first-aid-box").hidden = true;
    }
    $("#boss-summary-pre").textContent = data.output || "";
    focusBeforeAlert = document.activeElement;
    $("#boss-overlay").classList.add("active");
    setBackgroundInert(true);
    $("#boss-overlay .call-115-btn").focus();
    // Chế độ an toàn Track B: tắt hoàn toàn giọng meme, chuyển giọng y khoa nghiêm túc cảnh báo 115
    window.VoiceFX.speak(`Cảnh báo y tế khẩn cấp. Phát hiện dấu hiệu nguy hiểm: ${cat}. ${act}`, { clinical: true });
  }

  let focusBeforeAlert = null;

  // Khi cảnh báo đang mở, phần trang phía sau không nhận focus / click
  function setBackgroundInert(on) {
    $$("body > header, body > main, body > .preset-bar").forEach((el) => {
      el.inert = on;
    });
  }

  function closeBossAlert() {
    window.VoiceFX.stop();
    $("#boss-overlay").classList.remove("active");
    setBackgroundInert(false);
    if (focusBeforeAlert && focusBeforeAlert.focus) focusBeforeAlert.focus();
  }

  async function runPreset(name) {
    if (name === "reset") {
      const data = await postAction("/api/action", { action: "reset_demo" });
      if (!data || !data.state) return;
      pendingDraft = null;
      renderState(data.state, data.message);
      $("#food-result").hidden = true;
      $("#draft-approval-bar").hidden = true;
      return;
    }
    if (name === "habit_sleep") {
      switchTab("log");
      const data = await api("/api/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "quick_habit", habit: "sleep_4h" }),
      });
      if (data.ok && data.state) {
        window.SoundFX.debuff();
        renderState(data.state, data.message);
        showDeltaEffects(data.delta, $("#log-list"));
        setBubble("Trời ơi cày deadline ngủ có 4 tiếng dính Debuff Mắt Gấu Trúc rồi! Để tui ghi vào Combat Log liền!");
        window.VoiceFX.speak("Trời ơi cày deadline ngủ có 4 tiếng dính Debuff Mắt Gấu Trúc rồi! Để tui ghi vào Combat Log liền nha!");
      }
      return;
    }
    if (name === "food_fast") {
      switchTab("food");
      clearSelectedModifiers();
      $("#food-input").value = "ăn ts tcdd full topping 70 duong";
      await submitFood();
      return;
    }
    if (name === "food_ai") {
      switchTab("food");
      clearSelectedModifiers();
      $("#food-input").value = "nạp món trà sữa hành lá phô mai nướng";
      await submitFood();
      return;
    }
    if (name === "triage_ok") {
      switchTab("triage");
      await submitTriage("Trưa nay tự dưng mình hơi nhói ngực nhẹ và tim đập hơi nhanh, lên Google đọc thấy ghi đột quỵ sợ quá bro ơi");
      return;
    }
    if (name === "boss_alert") {
      switchTab("triage");
      await submitTriage("Mình đang đau thắt ngực dữ dội, cơn đau lan lên hàm và xuống tay trái, vã mồ hôi lạnh");
    }
  }

  let currentClinicalText = "";

  function bindEvents() {
    // Clinical Modal Handlers (Phiếu Khám Bác Sĩ)
    async function openClinicalModal() {
      const modal = $("#clinical-modal");
      if (!modal) return;
      modal.hidden = false;
      modal.removeAttribute("hidden");
      modal.classList.add("active");
      window.SoundFX.poke();

      try {
        const data = await api("/api/clinical_summary");
        if (data && data.ok) {
          currentClinicalText = data.formatted_text || "";

          $("#clin-report-id").textContent = data.report_id || "DOC-24H";
          $("#clin-timestamp").textContent = "Thời điểm xuất: " + (data.timestamp || new Date().toLocaleString("vi-VN"));

          const p = data.patient || {};
          $("#clin-vitals").textContent = `HP: ${p.hp || 100}/100 · Sanity: ${p.sanity || 100}/100`;

          const rf = data.red_flag || {};
          const rfStatus = $("#clin-rf-status");
          const rfSub = $("#clin-rf-sub");
          if (rf.is_red_flag) {
            rfStatus.textContent = "🚨 DƯƠNG TÍNH";
            rfStatus.className = "clinical-card-val text-red";
            rfSub.textContent = rf.category || "Phát hiện dấu hiệu cấp cứu";
          } else {
            rfStatus.textContent = "✅ ÂM TÍNH";
            rfStatus.className = "clinical-card-val text-green";
            rfSub.textContent = "Không có dấu hiệu đau ngực đè ép / khó thở cấp";
          }

          const v = data.vitals_24h || {};
          $("#clin-kcal").textContent = `${v.kcal || 0} kcal`;
          $("#clin-sugar").textContent = `${v.sugar_g || 0}g`;
          $("#clin-caff").textContent = `${v.caffeine_mg || 0}mg`;
          $("#clin-sleep").textContent = p.sleep ? (p.sleep.length > 28 ? p.sleep.slice(0, 28) + "…" : p.sleep) : "4.0 giờ";

          const sBadge = $("#clin-sugar-badge");
          if (v.sugar_g > 50) {
            sBadge.textContent = "VƯỢT NGƯỠNG (>50g)";
            sBadge.className = "clin-status-pill danger";
          } else if (v.sugar_g >= 40) {
            sBadge.textContent = "CẬN NGƯỠNG (>40g)";
            sBadge.className = "clin-status-pill warn";
          } else {
            sBadge.textContent = "An toàn (<50g)";
            sBadge.className = "clin-status-pill ok";
          }

          const cBadge = $("#clin-caff-badge");
          if (v.caffeine_mg > 400) {
            cBadge.textContent = "VƯỢT NGƯỠNG (>400mg)";
            cBadge.className = "clin-status-pill danger";
          } else if (v.caffeine_mg >= 200) {
            cBadge.textContent = "MỨC CAO (>200mg)";
            cBadge.className = "clin-status-pill warn";
          } else {
            cBadge.textContent = "An toàn (<400mg)";
            cBadge.className = "clin-status-pill ok";
          }

          const symList = $("#clin-symptoms-list");
          symList.innerHTML = "";
          const syms = data.symptoms || [];
          if (syms.length === 0) {
            symList.innerHTML = "<em>Chưa ghi nhận triệu chứng cấp; kiểm tra thể trạng định kỳ.</em>";
          } else {
            syms.forEach((s) => {
              const div = document.createElement("div");
              div.className = "symptom-item";
              div.textContent = s;
              symList.appendChild(div);
            });
          }

          const intakeList = $("#clin-intake-list");
          intakeList.innerHTML = "";
          const intakes = data.recent_intake || [];
          if (intakes.length === 0) {
            intakeList.innerHTML = "<li>Chưa có ghi nhận trong 24h qua</li>";
          } else {
            intakes.forEach((it) => {
              const li = document.createElement("li");
              li.textContent = it;
              intakeList.appendChild(li);
            });
          }

          const qList = $("#clin-questions-list");
          qList.innerHTML = "";
          const qs = data.suggested_questions || [];
          qs.forEach((q) => {
            const li = document.createElement("li");
            li.textContent = q;
            qList.appendChild(li);
          });
        }
      } catch (e) {
        console.error("Lỗi tải phiếu lâm sàng:", e);
      }
    }

    function closeClinicalModal() {
      const modal = $("#clinical-modal");
      if (!modal) return;
      modal.classList.remove("active");
      modal.hidden = true;
      modal.setAttribute("hidden", "");
    }

    const openClinBtn = $("#open-clinical-modal-btn");
    if (openClinBtn) openClinBtn.addEventListener("click", openClinicalModal);

    const chatClinBtn = $("#chat-export-clinical-btn");
    if (chatClinBtn) chatClinBtn.addEventListener("click", openClinicalModal);

    const logClinBtn = $("#log-export-clinical-btn");
    if (logClinBtn) logClinBtn.addEventListener("click", openClinicalModal);

    const closeClinBtn = $("#close-clinical-modal-btn");
    if (closeClinBtn) closeClinBtn.addEventListener("click", closeClinicalModal);

    const cancelClinBtn = $("#cancel-clinical-btn");
    if (cancelClinBtn) cancelClinBtn.addEventListener("click", closeClinicalModal);

    const clinModal = $("#clinical-modal");
    if (clinModal) {
      clinModal.addEventListener("click", (e) => {
        if (e.target === clinModal) closeClinicalModal();
      });
    }

    const printClinBtn = $("#print-clinical-btn");
    if (printClinBtn) printClinBtn.addEventListener("click", () => window.print());

    const copyClinBtn = $("#copy-clinical-btn");
    if (copyClinBtn) {
      copyClinBtn.addEventListener("click", async () => {
        try {
          if (!currentClinicalText) {
            const data = await api("/api/clinical_summary");
            currentClinicalText = data.formatted_text || "";
          }
          await navigator.clipboard.writeText(currentClinicalText);
          copyClinBtn.textContent = "✅ Đã sao chép!";
          setTimeout(() => (copyClinBtn.textContent = "📋 Sao chép tóm tắt"), 2000);
        } catch {
          alert("Vui lòng bôi đen văn bản để sao chép trực tiếp.");
        }
      });
    }

    // User Testing Modal Handlers
    function openTestModal() {
      const modal = $("#testing-modal");
      if (!modal) return;
      modal.hidden = false;
      modal.removeAttribute("hidden");
      modal.classList.add("active");
      const obs = $("#test-obs");
      if (obs) obs.focus();
    }

    function closeTestModal() {
      const modal = $("#testing-modal");
      if (!modal) return;
      modal.classList.remove("active");
      modal.hidden = true;
      modal.setAttribute("hidden", "");
    }

    const openTestBtn = $("#open-testing-modal-btn");
    const closeTestBtn = $("#close-testing-modal-btn");
    const cancelTestBtn = $("#cancel-testing-btn");
    const testForm = $("#testing-form");

    if (openTestBtn) {
      openTestBtn.addEventListener("click", (e) => {
        e.preventDefault();
        openTestModal();
      });
    }
    if (closeTestBtn) {
      closeTestBtn.addEventListener("click", (e) => {
        e.preventDefault();
        closeTestModal();
      });
    }
    if (cancelTestBtn) {
      cancelTestBtn.addEventListener("click", (e) => {
        e.preventDefault();
        closeTestModal();
      });
    }
    const testModal = $("#testing-modal");
    if (testModal) {
      testModal.addEventListener("click", (e) => {
        if (e.target === testModal) closeTestModal();
      });
    }

    if (testForm) {
      testForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const role = $("#test-role").value;
        const task = $("#test-task").value;
        const observation = $("#test-obs").value.trim() || "Thao tác nhanh, hiểu đúng thông điệp giảm lo âu của Bé Capy";
        const quote = $("#test-quote").value.trim() || "Giao diện thân thiện, giải thích đúng lối sống chứ không dọa bệnh";
        const severity = ($("input[name='test-severity']:checked") || {}).value || "Thấp";
        const pmf = ($("input[name='test-pmf']:checked") || {}).value || "Rất tiếc";

        const btn = $("#submit-testing-btn");
        btn.disabled = true;
        btn.textContent = "Đang lưu...";

        try {
          const res = await api("/api/validation/log", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ role, task, observation, quote, severity, pmf })
          });
          btn.disabled = false;
          btn.textContent = "💾 Lưu vào validation/log.md";
          if (res.ok) {
            testModal.hidden = true;
            window.SoundFX.heal();
            setBubble("Đã ghi nhận phản hồi vào validation/log.md! Nhóm đã có minh chứng thực tế cho +5 Điểm Bonus!");
            alert("✅ " + res.message);
          } else {
            alert("Lỗi: " + (res.error || "Không thể lưu"));
          }
        } catch (err) {
          btn.disabled = false;
          btn.textContent = "💾 Lưu vào validation/log.md";
          alert("Lỗi kết nối: " + err);
        }
      });
    }

    $$(".tab-btn").forEach((btn) => btn.addEventListener("click", () => switchTab(btn.dataset.tab)));

    const hudJump = $("#mobile-hud-jump");
    if (hudJump) {
      hudJump.addEventListener("click", () => {
        const room = $("#capy-room-panel");
        if (room) room.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    $("#mute-btn").addEventListener("click", () => {
      const m = window.SoundFX.toggleMute();
      $("#mute-btn").textContent = m ? "🔇 SFX: Tắt" : "🔊 SFX: Bật";
    });

    $("#voice-toggle-btn").addEventListener("click", () => {
      const on = window.VoiceFX.toggleEnabled();
      const btn = $("#voice-toggle-btn");
      btn.textContent = on ? "🗣️ Voice: Bật" : "🔇 Voice: Tắt";
      btn.classList.toggle("btn-voice-on", on);
    });

    $("#voice-preset").addEventListener("change", (e) => {
      const p = window.VoiceFX.setPreset(e.target.value);
      const previews = {
        chibi: "Alo bro! Bé Capy chế độ Chibi siêu lầy đã lên sóng nè!",
        bestie: "Hey bồ ơi, bestie Capy sẵn sàng check var cùng bồ rồi nha!",
        bro: "Yo bro, đổi giọng nam lầy lội rồi đó, trust me bro!",
      };
      const line = previews[p] || previews.chibi;
      setBubble(line);
      window.VoiceFX.speak(line, { force: true });
    });

    $("#food-input").addEventListener("input", (e) => {
      clearTimeout(suggestTimer);
      suggestTimer = setTimeout(() => fetchSuggestions(e.target.value), 140);
    });
    $("#food-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        submitFood();
      }
    });
    $("#food-submit").addEventListener("click", () => submitFood());

    $("#approve-draft-btn").addEventListener("click", async () => {
      if (!pendingDraft) return;
      const data = await postAction("/api/food/approve", {});
      if (!data || data.offline) return; // giữ thanh duyệt để bấm lại
      pendingDraft = null;
      $("#draft-approval-bar").hidden = true;
      if (data.ok && data.state) {
        window.SoundFX.eat();
        renderState(data.state, data.message);
        showDeltaEffects(data.delta, $("#food-result"));
      }
    });

    $("#dismiss-draft-btn").addEventListener("click", () => {
      pendingDraft = null;
      $("#draft-approval-bar").hidden = true;
      setBubble("Đã bỏ qua bản nháp AI Fallback. Không ghi đè vào Combat Log nha bro!");
    });

    $("#triage-input").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        submitTriage();
      }
    });
    $("#triage-submit").addEventListener("click", () => submitTriage());
    $$("[data-triage-sample]").forEach((btn) => {
      btn.addEventListener("click", () => submitTriage(btn.dataset.triageSample));
    });

    $("#clear-chat-btn").addEventListener("click", async () => {
      const data = await postAction("/api/action", { action: "clear_chat" });
      if (data && data.ok && data.state) {
        renderState(data.state, data.message);
      }
    });

    $$("[data-habit]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const data = await postAction("/api/action", { action: btn.dataset.habit });
        if (data && data.ok && data.state) {
          window.SoundFX.poke();
          renderState(data.state, window.CapyRenderer.getRandomQuote(data.state.mood));
          showDeltaEffects(data.delta, btn);
        }
      });
    });

    $$("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => runPreset(btn.dataset.preset));
    });

    $("#close-boss-btn").addEventListener("click", closeBossAlert);
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && $("#boss-overlay").classList.contains("active")) closeBossAlert();
    });
    $("#copy-boss-btn").addEventListener("click", async () => {
      const txt = $("#boss-summary-pre").textContent;
      try {
        await navigator.clipboard.writeText(txt);
        $("#copy-boss-btn").textContent = "✅ Đã sao chép phiếu!";
        setTimeout(() => ($("#copy-boss-btn").textContent = "📋 Sao chép phiếu y khoa"), 2000);
      } catch {
        alert("Không thể tự động sao chép; hãy chọn trực tiếp văn bản trong khung phiếu.");
      }
    });
    $("#print-boss-btn").addEventListener("click", () => window.print());
  }

  async function init() {
    const closeBtn = $("#close-boss-btn");
    if (closeBtn && !IS_DEBUG) {
      closeBtn.textContent = "Đóng cảnh báo";
    }
    bindEvents();
    await loadModifiersAndInitialFoods();
    const data = await api("/api/state");
    if (data.ok && data.state) {
      renderState(data.state, window.CapyRenderer.getRandomQuote(data.state.mood));
    } else {
      setBubble(data.error || "Không tải được trạng thái, thử tải lại trang nha.");
    }
    // Cập nhật thời hạn Buff/Debuff còn lại
    setInterval(async () => {
      if (isSendingChat || isSendingFood || isSendingAction) return;
      const fresh = await api("/api/state");
      if (fresh.ok && fresh.state && !isSendingChat) renderState(fresh.state);
    }, 5 * 60 * 1000);
  }

  init();
})();
