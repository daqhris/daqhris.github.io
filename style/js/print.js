// Shows the print button when scripts run, and loads every picture before printing.
document.querySelectorAll("[data-print]").forEach(function (button) {
  button.hidden = false;
  button.addEventListener("click", function () {
    var pictures = Array.from(document.images);
    pictures.forEach(function (p) { p.loading = "eager"; });
    var loaded = Promise.all(pictures.map(function (p) { return p.decode().catch(function () {}); }));
    var limit = new Promise(function (done) { setTimeout(done, 5000); });
    Promise.race([loaded, limit]).then(function () { window.print(); });
  });
});
