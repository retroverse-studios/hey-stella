// Spell Caster in a web page: the machine and the words, with no page in it.
//
// This file runs the real ROM in the 6502.ts emulator and sends it the same
// voice tokens a Hey Stella dongle would, on the same joystick lines with the
// same timing. It knows nothing about buttons or microphones, so the tests can
// run it in Node. play.js is the part that talks to the browser.
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.SpellCasterCore = factory();
})(this, function () {
  'use strict';

  var UP = 1, DOWN = 2, LEFT = 4, RIGHT = 8, FIRE = 16;
  var FRAME_MS = 1000 / 59.92;
  var CLOCKS_PER_LINE = 228;
  var IDLE_BEFORE_TOKEN_MS = 100;

  // The words and their tokens. The same numbers as profiles/spell-caster.toml.
  var TOKENS = {
    yes: 0x07, no: 0x08, start: 0x09,
    ember: 0x10, frost: 0x11, thunder: 0x12, shield: 0x13,
    mirror: 0x14, shadow: 0x15, heal: 0x16, banish: 0x17
  };
  var SPELLS = ['ember', 'frost', 'thunder', 'shield', 'mirror', 'shadow', 'heal', 'banish'];
  var COUNTERS = { ember: 'frost', frost: 'ember', thunder: 'shield', shadow: 'banish' };
  var STATES = ['title', 'windup', 'incoming', 'reflect', 'hit', 'victory', 'defeat'];

  // What a speech recogniser tends to write when it hears each word. Browser
  // recognisers expect sentences, not spells, so they reach for a likelier word.
  var HEARD_AS = {
    start: ['start', 'starts', 'started', 'stat'],
    yes: ['yes', 'yeah'],
    no: ['no', 'know'],
    ember: ['ember', 'embers', 'amber', 'umber', 'member'],
    frost: ['frost', 'frosts', 'frosty', 'frosted', 'crossed'],
    thunder: ['thunder', 'thunders'],
    shield: ['shield', 'shields', 'sealed', 'shilled'],
    mirror: ['mirror', 'mirrors', 'mira', 'mere'],
    shadow: ['shadow', 'shadows'],
    heal: ['heal', 'heals', 'heel', 'heels', "he'll", 'hill', 'healed'],
    banish: ['banish', 'banished', 'vanish', 'spanish']
  };
  var CANONICAL = {};
  Object.keys(HEARD_AS).forEach(function (word) {
    HEARD_AS[word].forEach(function (heard) { CANONICAL[heard] = word; });
  });

  // The words in a piece of recognised speech, in order, with every word the
  // game does not know left as null.
  function wordsIn(transcript) {
    var found = String(transcript).toLowerCase().match(/[a-z']+/g) || [];
    return found.map(function (word) { return CANONICAL[word] || null; });
  }

  // Follows one recogniser result as it grows and says which game words are new.
  // A recogniser reports its guess many times while you are still talking, and
  // the last word of a guess often changes, so that one waits unless it is
  // already a word we know.
  function Listener() {
    this.done = {};
  }
  Listener.prototype.hear = function (index, transcript, isFinal) {
    var words = wordsIn(transcript);
    var from = this.done[index] || 0;
    if (from > words.length) from = words.length;
    var upTo = words.length;
    if (!isFinal && upTo > 0 && words[upTo - 1] === null) upTo -= 1;
    var fresh = [];
    for (var i = from; i < upTo; i++) {
      if (words[i]) fresh.push(words[i]);
    }
    this.done[index] = Math.max(from, upTo);
    return fresh;
  };
  Listener.prototype.reset = function () {
    this.done = {};
  };

  function nibbleMask(nibble) {
    var mask = 0;
    if (nibble & 8) mask |= RIGHT;
    if (nibble & 4) mask |= LEFT;
    if (nibble & 2) mask |= DOWN;
    if (nibble & 1) mask |= UP;
    return mask;
  }

  // The joystick states that send one token, as [milliseconds, lines].
  // The same table as the dongle firmware and the Python host.
  function tokenTimeline(token) {
    var steps = [];
    var at = 0;
    [token >> 4, token & 15].forEach(function (nibble) {
      var lines = nibbleMask(nibble);
      steps.push([at, lines], [at + 5, lines | FIRE], [at + 55, lines], [at + 60, 0]);
      at += 110;
    });
    return steps;
  }

  // emulator: { Board, Config, Cartridge4k } from 6502.ts
  // rom: the bytes of spell-caster.bin
  // symbols: where the game keeps its variables
  function Machine(emulator, rom, symbols) {
    var self = this;
    this.symbols = symbols;
    this.board = new emulator.Board(emulator.Config.create({ tvMode: 0 }), new emulator.Cartridge4k(rom));
    this.bus = this.board.getBus();
    var video = this.board.getVideoOutput();
    this.width = video.getWidth();
    this.height = video.getHeight();
    this.pixels = new Uint32Array(this.width * this.height);
    this.frames = 0;
    this.frameDone = false;
    video.setSurfaceFactory(function () {
      var buffer = new Uint32Array(self.width * self.height);
      var surface = {
        getWidth: function () { return self.width; },
        getHeight: function () { return self.height; },
        getBuffer: function () { return buffer; },
        getByteOrder: function () { return 0; },
        fill: function (value) { buffer.fill(value); return surface; }
      };
      return surface;
    });
    video.newFrame.addHandler(function (surface) {
      self.pixels.set(surface.getBuffer());
      self.frameDone = true;
    });
    this.board.boot();

    var stick = this.board.getJoystick0();
    this.switches = [
      [UP, stick.getUp()], [DOWN, stick.getDown()], [LEFT, stick.getLeft()],
      [RIGHT, stick.getRight()], [FIRE, stick.getFire()]
    ];
    this.resetSwitch = this.board.getControlPanel().getResetButton();
    this.resetFrames = 0;

    this.keys = 0;           // lines held from the keyboard
    this.queue = [];         // tokens waiting to be sent
    this.sending = null;     // { steps, startedMs }
    this.lines = 0;          // lines down right now
    this.releasedMs = 0;     // when they last all came up
    this.clockMs = 0;        // emulated time

    this.lastState = -1;
    this.lastSpell = -1;
    this.onEvent = null;     // function(name, detail)
  }

  Machine.prototype.peek = function (name) {
    return this.bus.peek(this.symbols[name]);
  };

  // Send a word to the game as a voice token. Returns false if it is not a word.
  Machine.prototype.say = function (word) {
    if (!(word in TOKENS)) return false;
    if (this.queue.length < 8) this.queue.push(TOKENS[word]);
    return true;
  };

  Machine.prototype.setKeys = function (mask) {
    this.keys = mask;
  };

  Machine.prototype.pressReset = function () {
    this.resetFrames = 6;
    this.queue = [];
    this.sending = null;
  };

  Machine.prototype._chooseLines = function () {
    var now = this.clockMs;
    if (!this.sending && this.queue.length) {
      // A token starts from a joystick nobody has touched for a moment.
      if (this.lines !== 0) {
        this._setLines(0);
      } else if (now - this.releasedMs >= IDLE_BEFORE_TOKEN_MS) {
        this.sending = { steps: tokenTimeline(this.queue.shift()), startedMs: now };
      }
    }
    if (this.sending) {
      var elapsed = now - this.sending.startedMs;
      var steps = this.sending.steps;
      var mask = 0;
      for (var i = 0; i < steps.length && steps[i][0] <= elapsed; i++) mask = steps[i][1];
      this._setLines(mask);
      if (elapsed >= steps[steps.length - 1][0]) this.sending = null;
      return;
    }
    if (!this.queue.length) this._setLines(this.keys);
  };

  Machine.prototype._setLines = function (mask) {
    if (mask === 0 && this.lines !== 0) this.releasedMs = this.clockMs;
    this.lines = mask;
  };

  // Run the console for one TV frame. The picture is then in this.pixels.
  Machine.prototype.stepFrame = function () {
    this._chooseLines();
    for (var i = 0; i < this.switches.length; i++) {
      this.switches[i][1].toggle((this.lines & this.switches[i][0]) !== 0);
    }
    this.resetSwitch.toggle(this.resetFrames > 0);
    if (this.resetFrames > 0) this.resetFrames -= 1;

    this.frameDone = false;
    for (var line = 0; line < 700 && !this.frameDone; line++) this.board.tick(CLOCKS_PER_LINE);
    this.frames += 1;
    this.clockMs += FRAME_MS;
    this._watch();
  };

  // Tell whoever is listening when the game moves on.
  Machine.prototype._watch = function () {
    var state = this.peek('state');
    if (state === this.lastState) return;
    this.lastState = state;
    var name = STATES[state] || 'unknown';
    var detail = { state: name };
    if (name === 'incoming' || name === 'hit') {
      detail.spell = SPELLS[this.peek('enemySpell')] || null;
      detail.counter = COUNTERS[detail.spell] || null;
    }
    if (this.onEvent) this.onEvent(name, detail);
  };

  Machine.prototype.stateName = function () {
    return STATES[this.peek('state')] || 'unknown';
  };

  return {
    Machine: Machine, Listener: Listener, wordsIn: wordsIn, tokenTimeline: tokenTimeline,
    TOKENS: TOKENS, SPELLS: SPELLS, COUNTERS: COUNTERS, STATES: STATES, HEARD_AS: HEARD_AS,
    FRAME_MS: FRAME_MS, UP: UP, DOWN: DOWN, LEFT: LEFT, RIGHT: RIGHT, FIRE: FIRE
  };
});
