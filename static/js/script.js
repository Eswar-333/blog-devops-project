// Ask for confirmation before submitting forms marked with data-confirm.
document.querySelectorAll("form[data-confirm]").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });
});

// Fade out success messages after a few seconds.
setTimeout(function () {
  document.querySelectorAll(".flash-success").forEach(function (el) {
    el.style.display = "none";
  });
}, 5000);
