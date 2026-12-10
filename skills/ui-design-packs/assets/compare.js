const sheet = document.getElementById("pack-style");
const button = document.getElementById("compare");
button.addEventListener("click", () => {
  sheet.disabled = !sheet.disabled;
  button.setAttribute("aria-pressed", String(!sheet.disabled));
});
