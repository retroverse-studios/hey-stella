# Hey Stella

Say "left" and the Atari 2600 sees a joystick pushed left.

Hey Stella is an open, build-it-yourself voice controller for the 2600. It plugs into the joystick port and works with the games you already own. Homebrew authors can go further and read whole spoken words, which is what the Spell Caster demo game does.

Stella was Atari's codename for the 2600.

## Status

The software half works on a computer. Nothing has touched a real console yet.

| Part | State |
| --- | --- |
| Host program that hears words and turns them into joystick actions | Works with typed input and with recorded speech. Not yet tried with a live microphone. |
| Game profiles | 5 starter profiles. None played by a person yet. |
| Token test ROM | Builds for NTSC and PAL. Reads all 255 token values correctly in an emulator. |
| Dongle firmware | Written. Compiles and passes its tests on a computer. Never run on a board. |
| Dongle hardware | Parts list and a step-by-step build guide. Nobody has built one. |
| Spell Caster game | Playable in an emulator and in a web page, by voice token or joystick. Not yet on a console. |

## How it works

```
  microphone -> speech recogniser -> game profile -> dongle -> joystick port
                "jump"               jump = fire     pulls the fire pin low
```

A game profile is a short text file that says what each spoken word does in one game. "Jump" is the fire button in Pitfall! and something else in another game. Profiles live in [profiles/](profiles/) and anyone can add one.

The dongle is an ESP32-S3 board that costs about US$7, five transistors and a cut-up joystick extension cable. There is no custom circuit board. A Raspberry Pi works too.

## Try it now

You need Python 3.11 or newer.

```
pipx install "heystella[all]"
heystella pitfall --input text
```

Type `right`, `jump`, `stop` and watch what the joystick would do. Leave off `--input text` to use your voice. More in [host/README.md](host/README.md).

There is also a [landing page](https://heystella.retroverse.studio) with a demo that runs in the browser.

## The token test ROM

![The test ROM showing token 12 and a count of 01](docs/images/token-test.png)

A homebrew game can receive a number for each spoken word. This ROM shows the last number received in yellow and how many have arrived in blue. Source and build steps are in [rom/token-test/](rom/token-test/).

## Spell Caster

![Spell Caster: a shadow spell on its way](docs/images/spell-caster-duel.png)

The demo game, and you can [play it in your browser](https://heystella.retroverse.studio/play/) by voice. An enemy wizard casts a spell and you say the counter before the timer runs out. Ember beats frost, frost beats ember, shield stops thunder and banish clears shadow. It also plays with a joystick. The manual is in [rom/spell-caster/](rom/spell-caster/).

## Where to go next

| You want to | Read |
| --- | --- |
| See the whole plan | [docs/PLAN.md](docs/PLAN.md) |
| Build the dongle | [docs/build-guide.md](docs/build-guide.md) |
| Understand the circuit | [docs/hardware.md](docs/hardware.md) |
| Add voice words for a game | [profiles/README.md](profiles/README.md) |
| Add voice input to your homebrew | [docs/token-spec.md](docs/token-spec.md) |
| Check where a fact came from | [docs/REFERENCES.md](docs/REFERENCES.md) |
| Help out | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Works alongside AtariVox

AtariVox makes the 2600 talk. Hey Stella makes it listen. They use different ports and do not overlap, so a game can use both.

## How it is made

Michael Borck had the idea for Hey Stella and directs the work. Generative AI models were used all through its development, for brainstorming, for trying out versions, and for writing most of the code, firmware and text. He reviews and approves what is published. [`AI-USE.md`](AI-USE.md) has the full account.

## Licence

MIT. See [LICENSE](LICENSE).

Atari and Atari 2600 are trademarks of their owner. Stella is also the name of an excellent emulator, which this project uses and is not part of. This is a hobby project with no connection to either.
