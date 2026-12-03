(() => {
  "use strict";
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/service-worker.js", { scope: "/" }).catch(() => {});
    });
  }
  const navigation = document.getElementById("mobileNavigation");
  if (window.bootstrap?.Offcanvas) document.documentElement.classList.remove("no-js");
  const navigationToggle = document.getElementById("mobile-nav-toggle");
  if (navigation && navigationToggle) {
    navigation.addEventListener("show.bs.offcanvas", () => {
      navigationToggle.setAttribute("aria-expanded", "true");
      navigationToggle.setAttribute("aria-label", "Close navigation");
    });
    navigation.addEventListener("hidden.bs.offcanvas", () => {
      navigationToggle.setAttribute("aria-expanded", "false");
      navigationToggle.setAttribute("aria-label", "Open navigation");
      if (window.matchMedia("(max-width: 600px)").matches) navigationToggle.focus();
    });
    navigation.querySelectorAll("a[href]").forEach((link) => {
      link.addEventListener("click", () => {
        const instance = window.bootstrap?.Offcanvas?.getInstance(navigation);
        if (instance) instance.hide();
      });
    });
  }

  const root = document.documentElement;
  const button = document.getElementById("theme-toggle");
  if (!button) return;
  const stored = document.cookie.split("; ").find((part) => part.startsWith("itoms_theme="));
  const initial = stored ? decodeURIComponent(stored.split("=")[1]) : "light";
  root.setAttribute("data-bs-theme", initial === "dark" ? "dark" : "light");
  button.addEventListener("click", () => {
    const next = root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-bs-theme", next);
    document.cookie = "itoms_theme=" + encodeURIComponent(next) + "; Path=/; SameSite=Lax; Secure";
  });
})();
