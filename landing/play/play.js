// The play page: the screen, the microphone, the voice and the buttons.
// The game machine itself is in core.js.
(function () {
  'use strict';

  var core = window.SpellCasterCore;
  var params = new URLSearchParams(location.search);

  var canvas = document.getElementById('screen');
  var hint = document.getElementById('hint');
  var heardLine = document.getElementById('heard');
  var startBtn = document.getElementById('start-btn');
  var micBtn = document.getElementById('mic-btn');
  var micNote = document.getElementById('mic-note');
  var autoBtn = document.getElementById('auto-btn');
  var resetBtn = document.getElementById('reset-btn');
  var optSpeak = document.getElementById('opt-speak');
  var optHints = document.getElementById('opt-hints');
  var optSound = document.getElementById('opt-sound');
  var spellBox = document.getElementById('spells');
  var scope = document.getElementById('scope');
  var chainWord = document.getElementById('chain-word');
  var chainToken = document.getElementById('chain-token');
  var chainBits = document.getElementById('chain-bits');

  var machine = null;
  var booting = null;
  var audio = null;
  var context = canvas.getContext('2d');
  var image = null;
  var image32 = null;
  var lastTime = 0;
  var owed = 0;
  var incoming = null;       // the spell on its way, while one is
  var autoplay = false;
  var autoTimer = 0;
  var spellButtons = {};

  // ---- the machine and its picture ----

  function boot() {
    if (machine) return Promise.resolve(machine);
    if (booting) return booting;
    hint.textContent = 'Loading the game...';
    booting = fetch('spell-caster.bin')
      .then(function (reply) {
        if (!reply.ok) throw new Error('the game file did not load');
        return reply.arrayBuffer();
      })
      .then(function (bytes) {
        machine = new core.Machine(window.Emu6502, new Uint8Array(bytes), window.SpellCasterSymbols);
        machine.onEvent = onGameEvent;
        canvas.height = machine.height;
        image = context.createImageData(machine.width, machine.height);
        image32 = new Uint32Array(image.data.buffer);
        startSound();
        lastTime = 0;
        // A timer, not requestAnimationFrame. The game has to keep its own
        // time whatever the screen is doing, and a timer also runs where
        // nothing is being painted.
        setInterval(tick, 8);
        window.spellCaster = machine; // for poking at in the browser console
        return machine;
      })
      .catch(function (error) {
        booting = null;
        hint.textContent = 'The game could not start: ' + error.message;
        throw error;
      });
    return booting;
  }

  function startSound() {
    try {
      audio = new window.Emu6502.WebAudioDriver(2, 0);
      audio.init();
      audio.bind(machine.board.getWaveformChannels(), []);
      setSound();
    } catch (error) {
      audio = null; // the game still plays, silently
    }
  }

  function setSound() {
    if (!audio) return;
    var volume = optSound.checked ? 1 : 0;
    try {
      audio.setMasterVolume(0, volume);
      audio.setMasterVolume(1, volume);
    } catch (error) { /* no sound is not worth stopping for */ }
  }

  function tick() {
    var now = performance.now();
    if (!lastTime) lastTime = now;
    owed += Math.min(now - lastTime, 100); // a hidden tab does not get to catch up
    lastTime = now;
    var stepped = false;
    while (owed >= core.FRAME_MS) {
      machine.stepFrame();
      wires.push(machine.lines);
      if (wires.length > WIRE_HISTORY) wires.shift();
      owed -= core.FRAME_MS;
      stepped = true;
    }
    if (stepped) {
      draw();
      drawWires();
    }
  }

  function draw() {
    var pixels = machine.pixels;
    for (var i = 0; i < pixels.length; i++) image32[i] = pixels[i] | 0xff000000;
    context.putImageData(image, 0, 0);
  }

  // ---- the dongle's five wires, drawn like a logic analyser ----

  // On a console these are the joystick port's pins. In a token they are not
  // directions: four carry half the number each time and the fifth is the
  // signal to read it.
  var WIRES = [
    { bit: core.UP, name: 'pin 1', job: 'bit 0' },
    { bit: core.DOWN, name: 'pin 2', job: 'bit 1' },
    { bit: core.LEFT, name: 'pin 3', job: 'bit 2' },
    { bit: core.RIGHT, name: 'pin 4', job: 'bit 3' },
    { bit: core.FIRE, name: 'pin 6', job: 'read now' }
  ];
  var WIRE_HISTORY = 100; // a little under two seconds
  var wires = [];
  var scopeContext = scope.getContext('2d');
  var styles = getComputedStyle(document.documentElement);
  var COLOUR = {
    data: styles.getPropertyValue('--yellow').trim() || '#fcfc54',
    strobe: styles.getPropertyValue('--red').trim() || '#e0584a',
    idle: styles.getPropertyValue('--line').trim() || '#2b2b36',
    text: styles.getPropertyValue('--muted').trim() || '#a3a2ac'
  };

  function drawWires() {
    var width = scope.width;
    var height = scope.height;
    var left = 150;
    var rowHeight = height / WIRES.length;
    var step = (width - left - 8) / WIRE_HISTORY;
    scopeContext.clearRect(0, 0, width, height);
    scopeContext.font = '15px ui-monospace, Menlo, Consolas, monospace';
    scopeContext.textBaseline = 'middle';
    WIRES.forEach(function (wire, row) {
      var low = (row + 1) * rowHeight - 8;
      var high = row * rowHeight + 8;
      var colour = wire.bit === core.FIRE ? COLOUR.strobe : COLOUR.data;
      var active = wires.length && (wires[wires.length - 1] & wire.bit);
      scopeContext.fillStyle = active ? colour : COLOUR.text;
      scopeContext.fillText(wire.name, 8, (low + high) / 2);
      scopeContext.fillText(wire.job, 66, (low + high) / 2);
      // the resting line
      scopeContext.strokeStyle = COLOUR.idle;
      scopeContext.lineWidth = 2;
      scopeContext.beginPath();
      scopeContext.moveTo(left, low);
      scopeContext.lineTo(width - 8, low);
      scopeContext.stroke();
      // the pulses, newest at the right
      scopeContext.fillStyle = colour;
      var offset = WIRE_HISTORY - wires.length;
      for (var i = 0; i < wires.length; i++) {
        if (wires[i] & wire.bit) {
          scopeContext.fillRect(left + (offset + i) * step, high, Math.ceil(step), low - high + 1);
        }
      }
    });
  }

  function showChain(word) {
    var token = core.TOKENS[word];
    var bits = token.toString(2).padStart(8, '0');
    chainWord.textContent = word;
    chainToken.textContent = '$' + token.toString(16).toUpperCase().padStart(2, '0');
    chainBits.textContent = bits.slice(0, 4) + ' ' + bits.slice(4);
    [chainWord, chainToken, chainBits].forEach(function (value) {
      var link = value.parentNode;
      link.classList.add('fresh');
      setTimeout(function () { link.classList.remove('fresh'); }, 500);
    });
  }

  // ---- words going in ----

  // A word the player gave, by voice or by clicking.
  function cast(word, how) {
    boot().then(function () {
      if (machine.say(word)) {
        flash(word);
        showChain(word);
        heardLine.textContent = (how || 'Heard') + ': ' + word;
      }
    });
  }

  function flash(word) {
    var button = spellButtons[word];
    if (!button) return;
    button.classList.add('said');
    setTimeout(function () { button.classList.remove('said'); }, 350);
  }

  // ---- the microphone ----

  var Recogniser = window.SpeechRecognition || window.webkitSpeechRecognition;
  var recogniser = null;
  var listener = new core.Listener();
  var listening = false;

  function heard(word) {
    // With the enemy speaking, the microphone hears the enemy too. Its own
    // spell is never the right answer, so ignoring that one word costs nothing.
    if (optSpeak.checked && incoming === word) {
      heardLine.textContent = 'Heard: ' + word + ' (the enemy said that)';
      return;
    }
    cast(word);
  }

  function startListening() {
    recogniser = new Recogniser();
    recogniser.lang = 'en-US';
    recogniser.continuous = true;
    recogniser.interimResults = true;
    recogniser.maxAlternatives = 1;
    recogniser.onresult = function (event) {
      for (var i = event.resultIndex; i < event.results.length; i++) {
        var result = event.results[i];
        var words = listener.hear(i, result[0].transcript, result.isFinal);
        if (!words.length && result.isFinal) heardLine.textContent = 'Heard: "' + result[0].transcript.trim() + '" (not a spell)';
        words.forEach(heard);
      }
    };
    recogniser.onerror = function (event) {
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
        listening = false;
        showMicNote('The browser would not let this page use the microphone. Check the site permissions and try again.');
      } else if (event.error === 'network') {
        showMicNote('The browser could not reach its speech service. Clicking the words still works.');
      } else if (event.error === 'audio-capture') {
        listening = false;
        showMicNote('No microphone was found.');
      }
    };
    recogniser.onend = function () {
      // Browsers stop listening after a pause. Keep going until told to stop.
      if (!listening) return showMic();
      listener.reset();
      try { recogniser.start(); } catch (error) { listening = false; showMic(); }
    };
    listener.reset();
    try {
      recogniser.start();
      listening = true;
    } catch (error) {
      listening = false;
      showMicNote('The microphone could not be started.');
    }
    showMic();
  }

  function stopListening() {
    listening = false;
    if (recogniser) recogniser.stop();
    showMic();
  }

  function showMic() {
    micBtn.setAttribute('aria-pressed', listening ? 'true' : 'false');
    micBtn.textContent = listening ? 'Listening. Click to stop' : 'Use my microphone';
  }

  function showMicNote(text) {
    micNote.textContent = text;
    micNote.hidden = false;
    showMic();
  }

  // ---- the enemy's voice ----

  function speak(text) {
    if (!optSpeak.checked || !window.speechSynthesis || !window.SpeechSynthesisUtterance) return;
    try {
      window.speechSynthesis.cancel();
      var line = new SpeechSynthesisUtterance(text);
      line.lang = 'en-US';
      line.rate = 1.1;
      line.pitch = 0.6;
      window.speechSynthesis.speak(line);
    } catch (error) { /* a silent enemy is fine */ }
  }

  // ---- what the game is doing ----

  function setHint(html) {
    hint.innerHTML = html;
  }

  function wanted(word) {
    Object.keys(spellButtons).forEach(function (name) {
      spellButtons[name].classList.toggle('wanted', name === word);
    });
  }

  function onGameEvent(name, detail) {
    incoming = null;
    wanted(null);
    clearTimeout(autoTimer);
    if (name === 'title') {
      setHint('Say <b>start</b>, or press Start.');
      if (autoplay) autoTimer = setTimeout(function () { cast('start', 'Auto'); }, 1200);
    } else if (name === 'windup') {
      setHint('The enemy is gathering a spell...');
    } else if (name === 'incoming') {
      incoming = detail.spell;
      if (optHints.checked) {
        setHint('The enemy cast ' + detail.spell + '. Say <b>' + detail.counter + '</b>.');
        wanted(detail.counter);
      } else {
        setHint('The enemy cast a spell. What turns it back?');
      }
      speak(detail.spell);
      if (autoplay) autoTimer = setTimeout(function () { cast(detail.counter, 'Auto'); }, 900);
    } else if (name === 'reflect') {
      setHint('You turned it back.');
    } else if (name === 'hit') {
      setHint('It got through. ' + (detail.counter ? '<b>' + detail.counter + '</b> turns back ' + detail.spell + '.' : ''));
    } else if (name === 'victory') {
      setHint('Victory. A stronger wizard is coming.');
      speak('Victory');
    } else if (name === 'defeat') {
      setHint('Defeated. Say <b>start</b> to try again.');
      speak('Defeated');
      if (autoplay) autoTimer = setTimeout(function () { cast('start', 'Auto'); }, 3500);
    }
  }

  // ---- the buttons ----

  core.SPELLS.forEach(function (word) {
    var button = document.createElement('button');
    button.type = 'button';
    button.textContent = word;
    button.addEventListener('click', function () { cast(word, 'Clicked'); });
    spellBox.appendChild(button);
    spellButtons[word] = button;
  });

  startBtn.addEventListener('click', function () { cast('start', 'Clicked'); });

  resetBtn.addEventListener('click', function () {
    if (machine) machine.pressReset();
  });

  autoBtn.addEventListener('click', function () {
    autoplay = !autoplay;
    autoBtn.setAttribute('aria-pressed', autoplay ? 'true' : 'false');
    autoBtn.textContent = autoplay ? 'Playing itself. Click to stop' : 'Watch it play itself';
    clearTimeout(autoTimer);
    if (!autoplay) return;
    boot().then(function () {
      var state = machine.stateName();
      if (state === 'title' || state === 'defeat') cast('start', 'Auto');
    });
  });

  optSound.addEventListener('change', setSound);
  optSpeak.addEventListener('change', function () {
    if (!optSpeak.checked && window.speechSynthesis) window.speechSynthesis.cancel();
  });

  if (Recogniser) {
    micBtn.addEventListener('click', function () {
      micNote.hidden = true;
      if (listening) return stopListening();
      boot();
      startListening();
    });
  } else {
    micBtn.disabled = true;
    micBtn.textContent = 'No speech recognition here';
    showMicNoteQuietly('This browser cannot listen. Click the words, or use the keyboard. Chrome, Edge and Safari can listen.');
  }

  function showMicNoteQuietly(text) {
    micNote.textContent = text;
    micNote.hidden = false;
  }

  canvas.addEventListener('click', function () { boot(); });

  drawWires();

  // ?auto starts the game playing itself straight away. Used to check the page.
  if (params.has('auto')) {
    optSpeak.checked = false;
    autoBtn.click();
  }
})();
