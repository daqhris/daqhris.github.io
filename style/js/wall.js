// The wall, one work at a time: arrow keys, remote control, buttons or swipe.
(() => {
  const opener = document.getElementById("open-wall");
  const wall = document.getElementById("wall");
  const works = [...document.querySelectorAll("[data-wall]")];
  if (!opener || !wall || !wall.showModal || !works.length) return;

  const picture = wall.querySelector(".wall-picture img");
  const title = wall.querySelector(".wall-title");
  const note = wall.querySelector(".wall-note");
  const count = wall.querySelector(".wall-count");
  const next = wall.querySelector(".wall-next");
  let at = 0;
  let touch = null;

  const show = (i) => {
    at = (i + works.length) % works.length;
    const source = works[at].querySelector("img");
    picture.src = source.getAttribute("src");
    const width = Number(source.getAttribute("width"));
    const height = Number(source.getAttribute("height"));
    picture.setAttribute("width", width);
    picture.setAttribute("height", height);
    picture.style.setProperty("--ratio", width / height);
    picture.alt = source.alt;
    title.textContent = works[at].dataset.title;
    note.textContent = works[at].dataset.note;
    count.textContent = `${at + 1} / ${works.length}`;
  };

  opener.hidden = false;
  picture.removeAttribute("aria-hidden");
  opener.addEventListener("click", () => {
    show(0);
    wall.showModal();
    next.focus();
    if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(() => {});
  });
  next.addEventListener("click", () => show(at + 1));
  wall.querySelector(".wall-previous").addEventListener("click", () => show(at - 1));
  wall.querySelector(".wall-close").addEventListener("click", () => wall.close());
  wall.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" || e.key === "ArrowDown") show(at + 1);
    else if (e.key === "ArrowLeft" || e.key === "ArrowUp") show(at - 1);
    else return;
    e.preventDefault();
  });
  wall.addEventListener("touchstart", (e) => { touch = e.changedTouches[0].clientX; }, { passive: true });
  wall.addEventListener("touchend", (e) => {
    const moved = touch === null ? 0 : e.changedTouches[0].clientX - touch;
    if (Math.abs(moved) > 60) show(at + (moved < 0 ? 1 : -1));
    touch = null;
  });
  wall.addEventListener("close", () => {
    if (document.fullscreenElement) document.exitFullscreen();
    opener.focus();
  });
})();
