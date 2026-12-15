const languagePreference = (() => {
  const storageKey = "drawingOcrLanguage";

  function get() {
    try {
      const saved = window.localStorage.getItem(storageKey);
      if (saved === "zh" || saved === "en") {
        return saved;
      }
    } catch {}

    const preferred = navigator.language || navigator.languages?.[0] || "";
    return /^zh(?:-|$)/i.test(preferred) ? "zh" : "en";
  }

  function save(language) {
    try {
      window.localStorage.setItem(storageKey, language);
    } catch {}
  }

  return { get, save };
})();
