const slides = [...document.querySelectorAll("main section")];
const prev = document.querySelector("#prev");
const next = document.querySelector("#next");
const media = window.matchMedia("(prefers-reduced-motion: reduce)");
let current = -1;
let shown = false;

function updateControls() {
  prev.disabled = current === 0;
  const pending = slides[current].querySelector("[data-pending]");
  next.disabled = current === slides.length - 1 && !pending;
  next.textContent = pending ? "Reveal" : "Next";
  document.querySelector("#position").textContent = (current + 1) + " of " + slides.length;
}
function showSlide() {
  const old = slides[current];
  const oldBoxes = new Map();
  if (old && !media.matches)
    old.querySelectorAll("[data-match]").forEach(el => oldBoxes.set(el.dataset.match, el.getBoundingClientRect()));
  current = Math.max(0, slides.findIndex(s => "#" + s.id === location.hash));
  slides.forEach((s, i) => { s.hidden = i !== current; });
  const slide = slides[current];
  slide.querySelectorAll("[data-reveal]").forEach(el => el.toggleAttribute("data-pending", !media.matches));
  shown = media.matches;
  if (!media.matches && window.innerWidth > 580) {
    slide.querySelectorAll("[data-match]").forEach(el => {
      const from = oldBoxes.get(el.dataset.match);
      if (!from || !el.animate) return;
      const to = el.getBoundingClientRect();
      el.animate([{transform:"translate("+(from.left-to.left)+"px,"+(from.top-to.top)+"px)"}, {transform:"none"}],
                 {duration:300, easing:"ease-out"});
    });
  }
  document.title = slide.querySelector("h1").textContent + " · Campus handbook";
  updateControls();
}
function move(step) {
  const pending = slides[current].querySelectorAll("[data-pending]");
  if (step > 0 && pending.length && !shown) {
    for (const el of pending) {
      el.removeAttribute("data-pending");
      if (!media.matches && el.animate) el.animate([{opacity:0},{opacity:1}],{duration:200});
    }
    shown = true;
    updateControls();
    return;
  }
  if (slides[current + step]) location.hash = slides[current + step].id;
}
prev.onclick = () => move(-1);
next.onclick = () => move(1);
document.querySelector("#print").onclick = () => window.print();
window.addEventListener("hashchange", showSlide);
media.addEventListener("change",showSlide);
window.addEventListener("keydown", event => {
  if (event.altKey || event.ctrlKey || event.metaKey || event.defaultPrevented) return;
  if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
    event.preventDefault();
    move(event.key === "ArrowRight" ? 1 : -1);
  }
});
showSlide();
document.querySelector("nav").hidden = false;
