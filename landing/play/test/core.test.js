// Tests for the play page's machine, run in Node with no browser.
//
//   KEEP_MODULES=/tmp/play-modules sh landing/play/build.sh
//   NODE_PATH=/tmp/play-modules node landing/play/test/core.test.js
//
// They play the real ROM, built by build.sh, through the same code the page uses.

'use strict';

const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const here = path.join(__dirname, '..');
const core = require(path.join(here, 'core.js'));
const symbols = require(path.join(here, 'symbols.js'));
const rom = new Uint8Array(fs.readFileSync(path.join(here, 'spell-caster.bin')));

const unwrap = (m) => (m && m.default ? m.default : m);
const emulator = {
  Board: unwrap(require('6502.ts/lib/machine/stella/Board')),
  Config: unwrap(require('6502.ts/lib/machine/stella/Config')),
  Cartridge4k: unwrap(require('6502.ts/lib/machine/stella/cartridge/Cartridge4k')),
};

function newMachine() {
  const machine = new core.Machine(emulator, rom, symbols);
  machine.events = [];
  machine.onEvent = (name, detail) => machine.events.push({ frame: machine.frames, name, detail });
  return machine;
}

function run(machine, frames) {
  for (let i = 0; i < frames; i++) machine.stepFrame();
}

function runUntil(machine, state, limit = 600) {
  for (let i = 0; i < limit; i++) {
    machine.stepFrame();
    if (machine.stateName() === state) return;
  }
  assert.fail(`never reached ${state}: still ${machine.stateName()} after ${limit} frames`);
}

const tests = {
  'the picture is 160 wide and not blank on the title'() {
    const m = newMachine();
    run(m, 30);
    assert.strictEqual(m.width, 160);
    assert.strictEqual(m.stateName(), 'title');
    const colours = new Set(m.pixels);
    assert.ok(colours.size >= 4, `expected the title's colours, saw ${colours.size}`);
  },

  'saying start begins a game in voice mode'() {
    const m = newMachine();
    run(m, 30);
    assert.ok(m.say('start'));
    runUntil(m, 'windup', 60);
    assert.strictEqual(m.peek('voiceMode'), 1);
    assert.strictEqual(m.peek('hp'), 3);
  },

  'the right counter turns every spell back, to victory'() {
    const m = newMachine();
    run(m, 30);
    m.say('start');
    for (let round = 0; round < 3; round++) {
      runUntil(m, 'incoming');
      const event = m.events[m.events.length - 1];
      assert.ok(core.COUNTERS[event.detail.spell], `unexpected spell ${event.detail.spell}`);
      assert.strictEqual(event.detail.counter, core.COUNTERS[event.detail.spell]);
      run(m, 20);
      m.say(event.detail.counter);
      runUntil(m, 'reflect', 60);
    }
    runUntil(m, 'victory', 120);
    assert.strictEqual(m.peek('hp'), 3);
    assert.strictEqual(m.peek('wins'), 1);
  },

  'saying nothing loses'() {
    const m = newMachine();
    run(m, 30);
    m.say('start');
    runUntil(m, 'defeat', 1500);
    assert.strictEqual(m.peek('hp'), 0);
  },

  'a wrong word costs time and not a heart'() {
    const m = newMachine();
    run(m, 30);
    m.say('start');
    runUntil(m, 'incoming');
    run(m, 5);
    const before = m.peek('timerSeg');
    m.say('thunder'); // never the right answer
    run(m, 25);
    assert.strictEqual(m.stateName(), 'incoming');
    assert.ok(before - m.peek('timerSeg') >= 4, `timer went ${before} to ${m.peek('timerSeg')}`);
    assert.strictEqual(m.peek('hp'), 3);
  },

  'the keyboard works as a joystick'() {
    const m = newMachine();
    run(m, 30);
    m.setKeys(core.FIRE);
    run(m, 30); // held long enough to mean "I have a joystick"
    m.setKeys(0);
    runUntil(m, 'incoming');
    assert.strictEqual(m.peek('voiceMode'), 0);
  },

  'reset goes back to the title'() {
    const m = newMachine();
    run(m, 30);
    m.say('start');
    runUntil(m, 'incoming');
    m.pressReset();
    run(m, 10);
    assert.strictEqual(m.stateName(), 'title');
  },

  'token timing is the table in the token spec'() {
    const { LEFT, RIGHT, DOWN, FIRE } = core;
    assert.deepStrictEqual(core.tokenTimeline(0x4a), [
      [0, LEFT], [5, LEFT | FIRE], [55, LEFT], [60, 0],
      [110, RIGHT | DOWN], [115, RIGHT | DOWN | FIRE], [165, RIGHT | DOWN], [170, 0],
    ]);
  },

  'words are found in ordinary speech'() {
    assert.deepStrictEqual(core.wordsIn('Frost!').filter(Boolean), ['frost']);
    assert.deepStrictEqual(core.wordsIn('um, amber I think').filter(Boolean), ['ember']);
    assert.deepStrictEqual(core.wordsIn("he'll vanish").filter(Boolean), ['heal', 'banish']);
    assert.deepStrictEqual(core.wordsIn('what was that').filter(Boolean), []);
  },

  'a growing guess gives each word once'() {
    const l = new core.Listener();
    assert.deepStrictEqual(l.hear(0, 'fro', false), []);            // not a word yet, and it may change
    assert.deepStrictEqual(l.hear(0, 'frost', false), ['frost']);
    assert.deepStrictEqual(l.hear(0, 'frost', false), []);
    assert.deepStrictEqual(l.hear(0, 'frost shield', false), ['shield']);
    assert.deepStrictEqual(l.hear(0, 'frost shield', true), []);
    assert.deepStrictEqual(l.hear(1, 'banish', true), ['banish']);  // the next thing said
  },

  'a last word that changes is not lost'() {
    const l = new core.Listener();
    assert.deepStrictEqual(l.hear(0, 'am', false), []);
    assert.deepStrictEqual(l.hear(0, 'amber', false), ['ember']);
    const k = new core.Listener();
    assert.deepStrictEqual(k.hear(0, 'she', false), []);
    assert.deepStrictEqual(k.hear(0, 'shield', true), ['shield']);
  },
};

let failed = 0;
for (const [name, test] of Object.entries(tests)) {
  try {
    test();
    console.log(`ok   ${name}`);
  } catch (error) {
    failed++;
    console.log(`FAIL ${name}\n     ${error.message}`);
  }
}
console.log(`\n${Object.keys(tests).length - failed} of ${Object.keys(tests).length} pass`);
process.exit(failed ? 1 : 0);
