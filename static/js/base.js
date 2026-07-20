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
    ".section-head, .dish-tile, .quote, .special-banner, .reserve-panel"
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
})();
