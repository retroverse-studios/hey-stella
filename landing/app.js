// The demo on the landing page. A small copy of the rules in
// host/heystella/engine.py, running the words from profiles/pitfall.toml.
(function () {
  "use strict";

  var TAP_MS = 150;
  var OPPOSITE = { left: "right", right: "left", up: "down", down: "up" };

  // Keep in step with profiles/pitfall.toml.
  var WORDS = {
    left: { hold: ["left"] },
    right: { hold: ["right"] },
    stop: { release: "all" },
    jump: { tap: ["fire"] },
    hop: { tap: ["fire"] },
    climb: { hold: ["up"] },
    down: { hold: ["down"] },
    descend: { hold: ["down"] },
    drop: { tap: ["down"] }
  };
  var BUTTONS = ["right", "left", "jump", "climb", "down", "drop", "stop"];

  var held = {};
  var taps = []; // { lines, until }
  var readout = document.getElementById("readout");
  var cells = document.querySelectorAll("#demo [data-line]");

  function pressed() {
    var now = Date.now();
    var down = {};
    Object.keys(held).forEach(function (line) { down[line] = true; });
    taps = taps.filter(function (tap) { return tap.until > now; });
    taps.forEach(function (tap) {
      // A tap wins over a held opposite. Left and right are never down together.
      tap.lines.forEach(function (line) { delete down[OPPOSITE[line]]; });
      tap.lines.forEach(function (line) { down[line] = true; });
    });
    return down;
  }

  function draw(note) {
    var down = pressed();
    var names = [];
    cells.forEach(function (cell) {
      var on = !!down[cell.dataset.line];
      cell.classList.toggle("on", on);
      if (on) names.push(cell.dataset.line);
    });
    readout.textContent = note || ("joystick: " + (names.length ? names.join(" + ") : "released"));
  }

  function say(phrase) {
    phrase = phrase.trim().toLowerCase();
    if (!phrase) return;
    var word = WORDS[phrase];
    if (!word) {
      draw('"' + phrase + '" is not in this profile');
      return;
    }
    if (word.hold) {
      word.hold.forEach(function (line) {
        delete held[OPPOSITE[line]];
        held[line] = true;
      });
    } else if (word.release) {
      held = {};
      taps = [];
    } else if (word.tap) {
      taps.push({ lines: word.tap, until: Date.now() + TAP_MS });
      setTimeout(draw, TAP_MS + 10);
    }
    draw();
  }

  var wordsBox = document.getElementById("words");
  BUTTONS.forEach(function (phrase) {
    var button = document.createElement("button");
    button.type = "button";
    button.textContent = phrase;
    button.addEventListener("click", function () { say(phrase); });
    wordsBox.appendChild(button);
  });

  var input = document.getElementById("say-input");
  document.getElementById("say-form").addEventListener("submit", function (event) {
    event.preventDefault();
    say(input.value);
    input.value = "";
  });

  var copyButton = document.getElementById("copy-btn");
  copyButton.addEventListener("click", function () {
    var text = document.getElementById("install-cmd").textContent;
    if (!navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(function () {
      copyButton.textContent = "Copied";
      setTimeout(function () { copyButton.textContent = "Copy"; }, 1500);
    });
  });

  draw();
})();
