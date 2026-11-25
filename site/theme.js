// Apply the saved theme before the first paint (external file: the page's CSP allows no inline scripts).
try {
  const t = localStorage.getItem("jb-theme");
  if (t) document.documentElement.dataset.theme = t;
} catch (e) {
  /* storage unavailable: follow the system preference */
}
