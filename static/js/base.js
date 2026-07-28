(() => {
  const root = document.documentElement;
  const storageKey = "ml-theme";
  const toggles = Array.from(document.querySelectorAll(".theme-toggle"));

  const applyTheme = (theme) => {
    root.setAttribute("data-theme", theme);
    const isDark = theme === "dark";
    toggles.forEach((toggle) => {
      const darkIcon = toggle.querySelector("[data-icon-dark]");
      const lightIcon = toggle.querySelector("[data-icon-light]");
      if (!darkIcon || !lightIcon) return;
      darkIcon.classList.toggle("d-none", isDark);
      lightIcon.classList.toggle("d-none", !isDark);
    });
  };

  const saved = localStorage.getItem(storageKey);
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(saved || (prefersDark ? "dark" : "light"));

  toggles.forEach((toggle) => {
    toggle.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      localStorage.setItem(storageKey, next);
      applyTheme(next);
    });
  });

  // Reveal sections on scroll
  const revealables = document.querySelectorAll(
    ".section-head, .dish-tile, .quote, .special-banner, .reserve-panel, .menu-card, .offer-banner"
  );
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("animate-rise");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    revealables.forEach((el) => observer.observe(el));
  }

  // Register PWA service worker
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    });
  }

  // Dish image lightbox
  document.addEventListener("click", (event) => {
    const img = event.target.closest("[data-lightbox]");
    if (!img) return;
    event.preventDefault();
    const overlay = document.createElement("div");
    overlay.className = "lightbox-overlay";
    overlay.innerHTML = `<img src="${img.getAttribute("data-lightbox") || img.src}" alt="">`;
    overlay.addEventListener("click", () => overlay.remove());
    document.body.appendChild(overlay);
  });

  // Live order tracking poll
  const trackRoot = document.querySelector("[data-track-poll]");
  if (trackRoot) {
    const url = trackRoot.getAttribute("data-track-poll");
    const statusEl = trackRoot.querySelector("[data-track-status]");
    const etaEl = trackRoot.querySelector("[data-track-eta]");
    const pulse = () => {
      fetch(url, { headers: { Accept: "application/json" } })
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (!data) return;
          if (statusEl) statusEl.textContent = data.status_display;
          if (etaEl && data.eta) etaEl.textContent = data.eta;
          trackRoot.querySelectorAll("[data-step]").forEach((step) => {
            const key = step.getAttribute("data-step");
            step.classList.toggle("is-done", Boolean(data.done && data.done.includes(key)));
            step.classList.toggle("is-active", data.active === key);
          });
          if (data.terminal) clearInterval(timer);
        })
        .catch(() => {});
    };
    const timer = setInterval(pulse, 8000);
  }

  // Skeleton fade-in for lazy images
  document.querySelectorAll("img[loading='lazy']").forEach((img) => {
    img.classList.add("img-skeleton");
    if (img.complete) img.classList.add("is-loaded");
    else img.addEventListener("load", () => img.classList.add("is-loaded"));
  });

  // Flash deal countdown
  document.querySelectorAll("[data-flash-end]").forEach((banner) => {
    const end = Date.parse(banner.getAttribute("data-flash-end"));
    const el = banner.querySelector("[data-flash-timer]");
    if (!el || !end) return;
    const tick = () => {
      const diff = end - Date.now();
      if (diff <= 0) {
        el.textContent = "Ended";
        return;
      }
      const h = Math.floor(diff / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      const s = Math.floor((diff % 60000) / 1000);
      el.textContent = `${h}h ${m}m ${s}s`;
      setTimeout(tick, 1000);
    };
    tick();
  });

  // Home offers popup (auto-open once per browser session)
  const offersPopup = document.querySelector("[data-offers-popup]");
  if (offersPopup) {
    const dismissedKey = "offers-popup-dismissed";
    const delay = Number(offersPopup.getAttribute("data-offers-delay") || 500);
    const closeBtn = offersPopup.querySelector(".offers-popup__close");

    const openPopup = () => {
      offersPopup.hidden = false;
      requestAnimationFrame(() => offersPopup.classList.add("is-open"));
      document.body.classList.add("offers-popup-open");
      if (closeBtn) closeBtn.focus({ preventScroll: true });
    };

    const closePopup = () => {
      offersPopup.classList.remove("is-open");
      document.body.classList.remove("offers-popup-open");
      window.setTimeout(() => {
        offersPopup.hidden = true;
      }, 220);
      try {
        sessionStorage.setItem(dismissedKey, "1");
      } catch (_) {}
    };

    let alreadyDismissed = false;
    try {
      alreadyDismissed = sessionStorage.getItem(dismissedKey) === "1";
    } catch (_) {}

    if (!alreadyDismissed) {
      window.setTimeout(openPopup, delay);
    }

    offersPopup.querySelectorAll("[data-offers-close]").forEach((el) => {
      el.addEventListener("click", closePopup);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && offersPopup.classList.contains("is-open")) {
        closePopup();
      }
    });
  }
})();
