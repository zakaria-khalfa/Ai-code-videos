const canvas = document.querySelector("#canvas");
const timers = new Set();
let runId = 0;
let score = 0;

function later(fn, delay, id) {
  const timer = window.setTimeout(() => {
    timers.delete(timer);
    if (id === runId) fn();
  }, delay);
  timers.add(timer);
}

function setScore(value) {
  score = value;
  document.querySelector("#score-value").textContent = String(value);
  const circumference = 2 * Math.PI * 120;
  document.querySelector("#score-arc").style.strokeDashoffset = String(circumference * (1 - value / 20));
}

function reset() {
  for (const timer of timers) clearTimeout(timer);
  timers.clear();
  canvas.classList.remove("transitioning");
  canvas.dataset.scene = "teaser";
  document.querySelectorAll(".visible, .hidden, .current").forEach((node) => {
    node.classList.remove("visible", "hidden", "current");
  });
  document.querySelectorAll(".highlight").forEach((node) => node.classList.remove("on"));
  document.querySelector("#score-arc").style.strokeDashoffset = String(2 * Math.PI * 120);
  document.querySelector("#score-value").textContent = "0";
  score = 0;
}

function play() {
  const id = ++runId;
  reset();
  const events = [
    // Teaser question, then SmartStudy score bumper.
    [750, () => canvas.classList.add("transitioning")],
    [1450, () => {
      canvas.classList.remove("transitioning");
      canvas.dataset.scene = "intro";
      document.querySelector(".brand").classList.add("visible");
    }],
    [1800, () => document.querySelector(".score-block").classList.add("visible")],
    [2450, () => setScore(11)],
    [3050, () => setScore(16)],
    [3550, () => document.querySelector(".promo-claim").classList.add("visible")],
    [3900, () => document.querySelector(".claim-highlight").classList.remove("hidden")],
    [4350, () => document.querySelector(".blurred-question").classList.add("visible")],
    [5650, () => {
      document.querySelector(".claim-first").classList.add("hidden");
      document.querySelector(".claim-highlight").classList.add("hidden");
      document.querySelector(".claim-second").classList.add("visible");
    }],
    [6400, () => document.querySelector(".mini-steps").classList.add("visible")],
    [6600, () => document.querySelector('[data-mini="1"]').classList.add("visible")],
    [6850, () => document.querySelector('[data-mini="2"]').classList.add("visible")],
    [7100, () => document.querySelector('[data-mini="3"]').classList.add("visible")],
    [7350, () => document.querySelector('[data-mini="4"]').classList.add("visible")],
    [7600, () => {
      document.querySelector('[data-mini="5"]').classList.add("visible", "current");
      document.querySelector(".blurred-question").classList.remove("visible");
    }],
    [8100, () => document.querySelector(".fifth-banner").classList.add("visible")],
    [9150, () => canvas.classList.add("transitioning")],
    [9850, () => {
      canvas.classList.remove("transitioning");
      canvas.dataset.scene = "one";
    }],

    // Lesson 1: lexical field cues, example, highlighted answers and copy pill.
    [10000, () => document.querySelectorAll(".question-words span")[0].classList.add("visible")],
    [10300, () => document.querySelectorAll(".question-words span")[1].classList.add("visible")],
    [10600, () => document.querySelectorAll(".question-words span")[2].classList.add("visible")],
    [11350, () => document.querySelector(".example-one").classList.add("visible")],
    [11900, () => document.querySelector(".highlight.date").classList.add("on")],
    [12450, () => document.querySelector(".highlight.place").classList.add("on")],
    [13000, () => document.querySelector(".highlight.people").classList.add("on")],
    [13500, () => document.querySelector(".date-answer").classList.add("visible")],
    [13900, () => document.querySelector(".place-answer").classList.add("visible")],
    [14300, () => document.querySelector(".people-answer").classList.add("visible")],
    [14950, () => document.querySelector(".copy").classList.add("visible")],
    [15300, () => document.querySelector(".understand").classList.add("visible")],
    [16800, () => canvas.classList.add("transitioning")],
    [17500, () => {
      canvas.classList.remove("transitioning");
      canvas.dataset.scene = "two";
    }],

    // Lesson 2: identifying the author's presence and subjective clues.
    [17850, () => document.querySelectorAll(".topic-two .pill")[0].classList.add("visible")],
    [18250, () => document.querySelectorAll(".topic-two .pill")[1].classList.add("visible")],
    [18900, () => document.querySelector(".example-two").classList.add("visible")],
    [19500, () => document.querySelectorAll(".marked")[0].classList.add("visible")],
    [20000, () => document.querySelectorAll(".marked")[1].classList.add("visible")],
    [20500, () => document.querySelectorAll(".marked")[2].classList.add("visible")],
    [21700, () => document.querySelector(".verdict").classList.add("visible")],
  ];
  events.forEach(([delay, fn]) => later(fn, delay, id));
  later(() => play(), 25300, id);
}

play();
document.querySelector("#replay").addEventListener("click", () => play());
document.querySelector(".copy").addEventListener("click", async () => {
  const text = "Quand : 1er novembre 1954\nOù : Alger\nQui : moudjahidines";
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const input = document.createElement("textarea");
    input.value = text;
    input.style.position = "fixed";
    input.style.opacity = "0";
    document.body.appendChild(input);
    input.select();
    document.execCommand("copy");
    input.remove();
  }
  const toast = document.querySelector(".toast");
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 1400);
});
