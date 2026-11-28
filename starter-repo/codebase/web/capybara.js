/**
 * Bộ hiển thị nhân vật "Bé Capy Đang Cố Sống" bằng 6 ảnh ĐỘNG (Animated WebP 15-18 FPS)
 * (chill, sleepy, caffeine, sugar, spicy, healed) kèm preloading mượt mà,
 * hiệu ứng nảy đàn hồi GPU (transform/opacity) & bắn sticker meme khi chọc Bé Capy.
 */
(function (global) {
  const ASSET_MAP = {
    chill: "/assets/capy_chill.webp",
    sleepy: "/assets/capy_sleepy.webp",
    caffeine: "/assets/capy_caffeine.webp",
    sugar: "/assets/capy_sugar.webp",
    spicy: "/assets/capy_spicy.webp",
    healed: "/assets/capy_healed.webp"
  };

  const POKE_STICKERS = {
    chill: ["🍊", "✨", "🌿", "☀️", "💛"],
    sleepy: ["💤", "🌙", "😴", "☕", "✨"],
    caffeine: ["⚡", "☕", "💥", "👀", "⚡"],
    sugar: ["🧋", "💖", "⭐", "✨", "🍓"],
    spicy: ["🔥", "🌶️", "💨", "😭", "🔥"],
    healed: ["💧", "✨", "🍊", "💚", "💖"]
  };

  const MEME_QUOTES = {
    chill: [
      "Quýt trên đầu, đời không sầu. Nhưng nhớ uống nước đều nha bro.",
      "HP đang ổn áp. Đừng order trà sữa 100% đường lúc 11h đêm nữa nha.",
      "Tâm bất biến giữa dòng deadline vạn biến.",
      "Hôm nay nhìn cũng ra dáng người biết chăm sóc bản thân đấy!"
    ],
    sleepy: [
      "Mắt Gấu Trúc cấp độ 99… Não đang chạy bằng niềm tin là chính.",
      "Ngủ 4 tiếng mà vẫn đòi tỉnh như sáo? Phép màu không có thật đâu bro.",
      "Zzz… Đừng tra Google xem ngáp nhiều có phải bệnh lạ không nha.",
      "Cơ thể gửi thông báo: Làm Micro-Quest nghỉ mắt ngay trước khi sập nguồn!"
    ],
    caffeine: [
      "Máu bây giờ 70% là cà phê phin Robusta rồi! Tim đập theo nhịp EDM luôn!",
      "Uống thêm ly nữa là mình nhìn thấy cả âm thanh luôn đó bro!",
      "Tay hơi run, mắt mở trừng: bấm làm Micro-Quest uống 400ml nước giải độc đi!",
      "Caffeine vượt ngưỡng rồi — hồi hộp là do ly phin chứ chưa tới lúc hồi sinh đâu."
    ],
    sugar: [
      "Vui mồm +Sanity, nhưng 60 phút nữa buồn ngủ gục trên bàn cho xem!",
      "Full topping là chân ái… cho tới khi tụt đường huyết chiều nay.",
      "Trà sữa ngon thật, nhưng xin nhẹ Micro-Quest 400ml nước để Tòa giảm án nào.",
      "Đang dính Debuff [Đường Huyết Tăng Vọt] — đi lại 5 phút cứu bồ đi!"
    ],
    spicy: [
      "Mì cay cấp 3 xong đòi đi nằm liền? Dạ dày gửi đơn khiếu nại ngay lập tức!",
      "Khói bốc lên đầu rồi bro ơi… Đừng nằm ngay trong 2 tiếng tới nha!",
      "Nhói ngực sau bát mì cay + cà phê? Bấm 'Soi Lỗi' để mình lôi Combat Log ra vả tỉnh!",
      "Làm Micro-Quest uống nước ấm từng ngụm nhỏ thôi, đừng đổ thêm dầu vào lửa!"
    ],
    healed: [
      "Ôi giời ơi mát ruột! Nước lọc đúng là bình máu xịn nhất game này.",
      "+HP thành công! Bé Capy đã gỡ bớt Debuff và lấy lại phong độ.",
      "Cứ giữ nhịp này thì Google hết cửa dọa bạn luôn!",
      "Đội quýt chill tiếp thôi — cơ thể cảm ơn bạn rất nhiều!"
    ]
  };

  // Nạp trước 6 ảnh động SAU khi trang đã tải xong, để không tranh băng thông với nội dung chính
  global.addEventListener("load", () => {
    setTimeout(() => {
      Object.values(ASSET_MAP).forEach((src) => {
        const img = new Image();
        img.src = src;
      });
    }, 1500);
  });

  function getRandomQuote(mood) {
    const list = MEME_QUOTES[mood] || MEME_QUOTES.chill;
    return list[Math.floor(Math.random() * list.length)];
  }

  function triggerPokeFx(container, mood) {
    if (!container) return;
    // Spring squash-and-stretch (GPU transform only)
    container.classList.remove("is-poked");
    void container.offsetWidth;
    container.classList.add("is-poked");

    // Burst 6 mood-matching stickers outward (auto-removed after 750ms)
    const icons = POKE_STICKERS[mood] || POKE_STICKERS.chill;
    const count = 6;
    for (let i = 0; i < count; i++) {
      const span = document.createElement("span");
      span.className = "poke-sticker";
      span.textContent = icons[i % icons.length];
      const angle = (-Math.PI * 0.85) + (i / (count - 1)) * (Math.PI * 0.7) + (Math.random() - 0.5) * 0.25;
      const dist = 54 + Math.random() * 36;
      span.style.setProperty("--tx", `${Math.round(Math.cos(angle) * dist)}px`);
      span.style.setProperty("--ty", `${Math.round(Math.sin(angle) * dist - 18)}px`);
      span.style.setProperty("--rot", `${Math.round((Math.random() - 0.5) * 44)}deg`);
      container.appendChild(span);
      setTimeout(() => {
        if (span.parentNode) span.remove();
      }, 760);
    }
  }

  function renderCapyScene(mood) {
    const key = ASSET_MAP[mood] ? mood : "chill";
    const src = ASSET_MAP[key];
    return `
      <div class="capy-art-wrap capy-art-${key}" id="capy-hero" role="button" tabindex="0" aria-label="Chọc Bé Capy để nghe thoại meme">
        <img src="${src}" alt="Bé Capy Đang Cố Sống — hoạt ảnh ${key}" class="capy-art-img" draggable="false" />
        <span class="live-anim-pill" aria-hidden="true">● LIVE 2D</span>
      </div>`;
  }

  global.CapyRenderer = { renderCapyScene, getRandomQuote, triggerPokeFx };
})(window);
