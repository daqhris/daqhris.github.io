// Prints the wall as an A6 postcard. The postcard stylesheet is switched on only while printing,
// and the wall on screen is copied onto the front, so both always match.
(function () {
  var button = document.getElementById("print-postcard");
  var style = document.getElementById("print-style");
  var wall = document.querySelector(".wall-svg");
  var slot = document.getElementById("pc-art");
  if (!button || !style || !wall || !slot) return;
  button.parentElement.hidden = false;
  button.addEventListener("click", function () {
    var art = wall.cloneNode(true);
    art.querySelectorAll("a").forEach(function (a) {
      var g = document.createElementNS("http://www.w3.org/2000/svg", "g");
      while (a.firstChild) g.appendChild(a.firstChild);
      a.replaceWith(g);
    });
    slot.replaceChildren(art);
    window.addEventListener("afterprint", function () {
      style.media = "not all";
      slot.replaceChildren();
    }, { once: true });
    style.media = "print";
    window.setTimeout(function () { window.print(); }, 60);
  });
})();
