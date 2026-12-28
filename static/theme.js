// Light/dark theme.        Spec: openspec/changes/update-web-ui-design
//
// Loaded in <head> WITHOUT defer, so it runs before the page is drawn: the right theme is set
// on <html data-theme="..."> immediately and there is no flash of the wrong colours.
// The toggle button itself is wired up in app.js, using window.Theme.
(function () {
  "use strict";
  const KEY = "study-notes-theme";

  // A choice saved with the toggle wins; otherwise the page starts light, whatever the OS uses.
  // (systemDark is kept as a parameter for compatibility but no longer changes the default.)
  function pickTheme(saved, systemDark) {
    if (saved === "light" || saved === "dark") return saved;
    return "light";
  }

  if (typeof module !== "undefined" && module.exports) {  // Node (tests): just the logic
    module.exports = { pickTheme, KEY };
    return;
  }

  // localStorage can throw (some private windows, blocked storage): then just use light.
  function saved() {
    try { return localStorage.getItem(KEY); } catch { return null; }
  }
  function save(theme) {
    try { localStorage.setItem(KEY, theme); } catch { /* not saved; the toggle still works */ }
  }

  const query = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  const apply = (theme) => { document.documentElement.dataset.theme = theme; };
  apply(pickTheme(saved(), query ? query.matches : false));

  window.Theme = {
    current: () => document.documentElement.dataset.theme,
    set(theme) { apply(theme); save(theme); },
  };
})();
