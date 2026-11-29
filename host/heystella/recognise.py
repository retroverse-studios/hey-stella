"""Speech to phrases, using Vosk limited to the words in one profile."""

from __future__ import annotations

import json

SAMPLE_RATE = 16000
UNKNOWN = "[unk]"
DEFAULT_MODEL = "vosk-model-small-en-us-0.15"


class PhraseMatcher:
    """Finds profile phrases in the recogniser's running guess.

    Vosk reports a partial guess many times a second while someone is talking,
    then a final result when they pause. Acting on partials saves the length of
    that pause, which is most of the delay. The one case that has to wait is a
    phrase that begins a longer one: after "tap" we cannot act until we know
    whether "tap left" is coming.
    """

    def __init__(self, phrases):
        self.phrases = set(phrases)
        self.longest = max((len(p.split()) for p in self.phrases), default=1)
        self.prefixes = set()
        for phrase in self.phrases:
            words = phrase.split()
            for n in range(1, len(words)):
                self.prefixes.add(" ".join(words[:n]))
        self.consumed = 0
        # (phrase, index after its last word) for this utterance, for latency timing.
        self.spans: list[tuple[str, int]] = []

    def feed(self, words: list[str], final: bool) -> list[str]:
        """Take the words heard so far in this utterance. Return phrases to act on."""
        if len(words) < self.consumed:
            # The recogniser changed its mind about words we already used.
            self.consumed = len(words)
        found = []
        while self.consumed < len(words):
            rest = words[self.consumed:]
            if rest[0] == UNKNOWN:
                self.consumed += 1
                continue
            match = 0
            for n in range(min(self.longest, len(rest)), 0, -1):
                if " ".join(rest[:n]) in self.phrases:
                    match = n
                    break
            # Everything left could still be the start of something longer.
            could_grow = len(rest) < self.longest and " ".join(rest) in self.prefixes
            if not final and could_grow:
                break
            if match:
                self.consumed += match
                phrase = " ".join(rest[:match])
                self.spans.append((phrase, self.consumed))
                found.append(phrase)
            else:
                self.consumed += 1
        if final:
            self.consumed = 0
            self.spans = []
        return found


class VoskListener:
    """Feed it 16 kHz mono 16-bit audio. It returns the phrases it hears."""

    def __init__(self, phrases, model: str | None = None):
        import vosk

        vosk.SetLogLevel(-1)
        # A path loads that folder. A name downloads the model once to ~/.cache/vosk.
        if model and ("/" in model or model.startswith(".")):
            self.model = vosk.Model(model_path=model)
        else:
            self.model = vosk.Model(model_name=model or DEFAULT_MODEL)
        words = sorted({w for p in phrases for w in p.split()})
        self.missing = [w for w in words if self.model.vosk_model_find_word(w) < 0]
        grammar = json.dumps(sorted(phrases) + [UNKNOWN])
        self.recogniser = vosk.KaldiRecognizer(self.model, SAMPLE_RATE, grammar)
        self.recogniser.SetWords(True)
        self.matcher = PhraseMatcher(phrases)
        self.heard_s = 0.0
        self.pending: list[tuple[str, int, float]] = []
        # (phrase, seconds between the end of the word and acting on it)
        self.latencies: list[tuple[str, float]] = []

    def accept(self, audio: bytes) -> list[str]:
        self.heard_s += len(audio) / 2 / SAMPLE_RATE
        if self.recogniser.AcceptWaveform(audio):
            result = json.loads(self.recogniser.Result())
            words = result.get("text", "").split()
            found = self.matcher.feed(words, final=True)
            self._time_phrases(result.get("result", []), words, found)
            return found
        words = json.loads(self.recogniser.PartialResult()).get("partial", "").split()
        before = len(self.matcher.spans)
        found = self.matcher.feed(words, final=False)
        for phrase, end_index in self.matcher.spans[before:]:
            self.pending.append((phrase, end_index, self.heard_s))
        return found

    def _time_phrases(self, timed_words, words, found_at_final) -> None:
        # Vosk only gives word times in the final result, so latency is worked
        # out after the fact: when we acted, minus when the last word ended.
        def ended(phrase, end_index):
            size = len(phrase.split())
            if end_index > len(timed_words) or " ".join(words[end_index - size:end_index]) != phrase:
                return None
            return timed_words[end_index - 1]["end"]

        for phrase, end_index, acted_at in self.pending:
            word_end = ended(phrase, end_index)
            if word_end is not None:
                self.latencies.append((phrase, acted_at - word_end))
        # Phrases first heard at the pause sit at the end of the word list.
        end_index = len(words)
        for phrase in reversed(found_at_final):
            word_end = ended(phrase, end_index)
            if word_end is not None:
                self.latencies.append((phrase, self.heard_s - word_end))
            end_index -= len(phrase.split())
        self.pending = []
