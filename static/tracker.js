/*
 * PrintQ live tracker
 * -------------------
 * Every few seconds, ask the server for this order's status (a tiny JSON
 * request), and update the page WITHOUT reloading it. This is called "polling".
 *
 * When the status changes to "ready", alert the student:
 *   - big green banner + the browser tab title changes
 *   - a beep sound and phone vibration
 *   - a browser notification (if they allowed it)
 */
const PrintQTracker = (() => {
  const POLL_EVERY_MS = 5000;
  const tracker = document.getElementById("tracker");
  const apiUrl = tracker.dataset.api;
  const token = tracker.dataset.token;
  const originalTitle = document.title;

  let lastStatus = null;
  let audioCtx = null;
  let timer = null;

  // ---------- update the page from the data ----------
  function render(data) {
    // status pill
    const pill = document.getElementById("status-pill");
    pill.textContent = data.label;
    pill.className = "status status-" + data.status;

    // progress bar: steps before the current one are "done", current is "active"
    document.querySelectorAll("#stepper li").forEach((li) => {
      const i = Number(li.dataset.step);
      li.classList.toggle("done", i < data.step || data.status === "collected");
      li.classList.toggle("active", i === data.step && data.status !== "collected");
    });

    // queue position
    const q = document.getElementById("queue-info");
    if (data.status === "in_queue") {
      q.textContent = data.orders_ahead === 0
        ? "You're next! 🙌"
        : `${data.orders_ahead} order${data.orders_ahead === 1 ? "" : "s"} ahead of you`;
    } else if (data.status === "printing") {
      q.textContent = "Your pages are printing right now 🖨️";
    } else {
      q.textContent = "";
    }

    // show only the boxes meant for this status
    document.querySelectorAll("[data-show-when]").forEach((el) => {
      el.hidden = el.dataset.showWhen !== data.status;
    });

    document.title = data.status === "ready" ? `✅ READY: Token ${token}` : originalTitle;

    // the alert button is useless once it's ready or collected
    const done = data.status === "ready" || data.status === "collected";
    document.getElementById("notify-btn").hidden = done;

    // fire the alert only when the status CHANGES to ready (not on first load)
    if (data.status === "ready" && lastStatus && lastStatus !== "ready") {
      alertReady();
    }
    lastStatus = data.status;

    // nothing more can happen after collection, so stop asking the server
    if (data.status === "collected") stop();
  }

  // ---------- ask the server ----------
  async function poll() {
    try {
      const res = await fetch(apiUrl, { cache: "no-store" });
      if (res.ok) render(await res.json());
    } catch (e) {
      // no internet for a moment; just try again next time
    }
  }

  function stop() {
    clearInterval(timer);
    document.querySelector(".live").hidden = true;
  }

  // ---------- alerts ----------
  function beep() {
    if (!audioCtx) return; // browsers only allow sound after the user tapped something
    [0, 0.35, 0.7].forEach((delay) => {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.frequency.value = 880;
      gain.gain.setValueAtTime(0.3, audioCtx.currentTime + delay);
      gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + delay + 0.3);
      osc.connect(gain).connect(audioCtx.destination);
      osc.start(audioCtx.currentTime + delay);
      osc.stop(audioCtx.currentTime + delay + 0.3);
    });
  }

  function alertReady() {
    beep();
    if (navigator.vibrate) navigator.vibrate([300, 150, 300, 150, 300]);
    if ("Notification" in window && Notification.permission === "granted") {
      new Notification("Your prints are ready! 🎉", {
        body: `Token ${token}: collect them at the counter.`,
      });
    }
  }

  // The button does two things: unlocks sound, and asks for notification permission
  function setupNotifyButton() {
    const btn = document.getElementById("notify-btn");
    const msg = document.getElementById("notify-msg");
    btn.addEventListener("click", async () => {
      audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
      let text = "🔊 Sound alert is on. Keep this page open.";
      if ("Notification" in window && window.isSecureContext) {
        const permission = await Notification.requestPermission();
        if (permission === "granted") text = "🔔 You'll get a notification + sound. Keep this page open.";
      }
      msg.textContent = text;
      btn.textContent = "✅ Alerts on";
      btn.disabled = true;
    });
  }

  function start(initialData) {
    render(initialData);
    setupNotifyButton();
    if (initialData.status !== "collected") {
      timer = setInterval(poll, POLL_EVERY_MS);
    }
  }

  return { start };
})();
