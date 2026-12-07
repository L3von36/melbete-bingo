/* "Share my win" image card (bingo room). Draws a 1080x1350 PNG on a canvas from what the results
   screen already shows; nothing is sent to a server. */
(() => {
  "use strict";
  const ov = document.getElementById("winner-overlay");
  if (!ov) return;
  const loadImg = (src) => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = src; });

  async function makeCard(amount, cartela) {
    try { await document.fonts.ready; } catch (e) { /* ignore */ }
    const W = 1080, H = 1350, c = document.createElement("canvas");
    c.width = W; c.height = H;
    const g = c.getContext("2d");
    let bg = g.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, "#fff8f1"); bg.addColorStop(.52, "#f9e8f2"); bg.addColorStop(1, "#f3eafb");
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    [[180, 160, "rgba(221,42,123,.12)"], [900, 1150, "rgba(129,52,175,.12)"]].forEach(([x, y, col]) => {
      const r = g.createRadialGradient(x, y, 0, x, y, 620); r.addColorStop(0, col); r.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = r; g.fillRect(0, 0, W, H);
    });
    const logo = await loadImg("/static/img/eskibet-mark.svg");
    const lw = 240, lh = 240;
    g.drawImage(logo, (W - lw) / 2, 130, lw, lh);
    g.textAlign = "center";
    const brand = g.createLinearGradient(230, 0, 850, 0); brand.addColorStop(0, "#f58529"); brand.addColorStop(.52, "#dd2a7b"); brand.addColorStop(1, "#8134af");
    g.fillStyle = brand; g.font = "800 92px Sora, Inter, system-ui, sans-serif"; g.fillText("Eskibet", W / 2, 465);
    g.fillStyle = "#40384a"; g.font = "800 150px Sora, Inter, system-ui, sans-serif"; g.fillText("I WON!", W / 2, 740);
    g.fillStyle = "#292333"; g.font = "800 120px Sora, Inter, system-ui, sans-serif"; g.fillText(`${amount} ETB`, W / 2, 920);
    if (cartela) { g.fillStyle = "#766d80"; g.font = "600 52px Inter, system-ui, sans-serif"; g.fillText(`Cartela #${cartela}`, W / 2, 1010); }
    g.fillStyle = "#766d80"; g.font = "600 44px Inter, system-ui, sans-serif"; g.fillText("Play. Win. Cash out.", W / 2, 1250);
    return new Promise((res) => c.toBlob(res, "image/png"));
  }

  function preview(url) {
    const m = document.createElement("div");
    m.className = "melbete-share-modal";
    m.innerHTML = `<img src="${url}" alt="My Eskibet Bingo win"><p>Press and hold the image to save or share it.</p><button type="button">Close</button>`;
    m.querySelector("button").addEventListener("click", () => { m.remove(); URL.revokeObjectURL(url); });
    document.body.appendChild(m);
  }

  async function share(btn) {
    const p = document.getElementById("winner-payout"), sub = document.getElementById("winner-subtitle");
    const am = p && /You won\s+([\d.,]+)/i.exec(p.textContent || "");
    if (!am) return;
    const ca = sub && /#(\d+)/.exec(sub.textContent || "");
    btn.disabled = true;
    try {
      const blob = await makeCard(am[1], ca && ca[1]);
      const file = new File([blob], "eskibet-win.png", { type: "image/png" });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        try { await navigator.share({ files: [file], title: "Eskibet Bingo" }); return; }
        catch (e) { if (e && e.name === "AbortError") return; }
      }
      preview(URL.createObjectURL(blob));
    } finally { btn.disabled = false; }
  }

  new MutationObserver(() => {
    if (!ov.classList.contains("melbete-win") || document.getElementById("melbete-share-btn")) return;
    const p = document.getElementById("winner-payout");
    if (!p) return;
    const b = document.createElement("button");
    b.type = "button"; b.id = "melbete-share-btn"; b.className = "melbete-share-btn"; b.textContent = "\ud83c\udfc6 Share my win";
    b.addEventListener("click", () => share(b));
    p.insertAdjacentElement("afterend", b);
  }).observe(ov, { attributes: true, attributeFilter: ["class"] });
})();
