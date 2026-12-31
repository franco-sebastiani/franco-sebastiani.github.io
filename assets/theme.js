// Night mode. The page follows the device's day or night setting unless the reader chooses with the toggle, which
// this script adds to the navigation and which is remembered between visits. It loads in the <head>, so a saved
// choice applies before the page is drawn and the page never flashes in the other mode.

(function () {
  const KEY = "theme";
  const root = document.documentElement;
  const night = window.matchMedia("(prefers-color-scheme: dark)");

  // Browsers can refuse storage (private browsing): the toggle still works, but the choice is not remembered
  function saved() {
    try { return localStorage.getItem(KEY); } catch (error) { return null; }
  }
  function save(value) {
    try { localStorage.setItem(KEY, value); } catch (error) { /* not remembered */ }
  }

  const choice = saved();
  if (choice === "light" || choice === "dark") root.dataset.theme = choice;

  function current() {
    return root.dataset.theme || (night.matches ? "dark" : "light");
  }

  // The button names the mode it switches to
  function label(button) {
    button.textContent = current() === "dark" ? "Day mode" : "Night mode";
  }

  function addToggle() {
    const nav = document.querySelector("nav");
    if (!nav || nav.querySelector(".theme_toggle")) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "theme_toggle";
    label(button);
    button.addEventListener("click", () => {
      const next = current() === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      save(next);
      label(button);
    });
    night.addEventListener("change", () => label(button));   // the device switches while the page is open
    nav.append(button);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", addToggle);
  } else {
    addToggle();
  }
})();
