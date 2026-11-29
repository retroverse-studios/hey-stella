// Hey Stella dongle: the protocol and timing, with no hardware in it.
//
// This file is plain C++ with no Arduino calls, so the same code runs on the
// board and in the tests on a computer. heystella.ino feeds it characters and
// the time, and sets the pins to whatever update() returns.
//
// The commands and the token timing are described in docs/token-spec.md.

#ifndef HEYSTELLA_PROTOCOL_H
#define HEYSTELLA_PROTOCOL_H

#include <stdint.h>

namespace heystella {

const char VERSION_REPLY[] = "heystella 0.1.0";

// One bit per joystick line. A 1 means pressed.
const uint8_t UP = 1, DOWN = 2, LEFT = 4, RIGHT = 8, FIRE = 16;
const uint8_t ALL_LINES = 31;

// Let go of everything if the computer goes quiet for this long while a line
// is held. A crashed host must not leave a game walking left for ever.
const uint32_t WATCHDOG_MS = 5000;

// Lines stay released this long before a token starts, so the game sees a gap.
const uint32_t IDLE_BEFORE_TOKEN_MS = 100;

const uint8_t TOKEN_STEPS = 8;
const uint8_t QUEUE_SIZE = 8;

struct Step {
  uint16_t atMs;
  uint8_t mask;
};

// The direction lines for one 4-bit half of a token.
inline uint8_t nibbleMask(uint8_t nibble) {
  uint8_t mask = 0;
  if (nibble & 8) mask |= RIGHT;
  if (nibble & 4) mask |= LEFT;
  if (nibble & 2) mask |= DOWN;
  if (nibble & 1) mask |= UP;
  return mask;
}

// The eight joystick states that send one token. High half first.
// host/heystella/backends.py has the same table in token_timeline().
inline void tokenSteps(uint8_t token, Step steps[TOKEN_STEPS]) {
  uint16_t at = 0;
  uint8_t i = 0;
  for (uint8_t half = 0; half < 2; half++) {
    uint8_t lines = nibbleMask(half == 0 ? (token >> 4) : (token & 0x0F));
    steps[i].atMs = at;       steps[i++].mask = lines;          // directions first
    steps[i].atMs = at + 5;   steps[i++].mask = lines | FIRE;   // then fire: "read now"
    steps[i].atMs = at + 55;  steps[i++].mask = lines;          // fire off before the directions move
    steps[i].atMs = at + 60;  steps[i++].mask = 0;
    at += 110;
  }
}

class Dongle {
 public:
  Dongle()
      : held_(0), output_(0), lastCommandMs_(0), releasedAtMs_(0), lineLength_(0), lineTooLong_(false),
        queueHead_(0), queueCount_(0), sending_(false), tokenStartMs_(0), stepIndex_(0) {}

  // Give it each character that arrives. When a line is complete it returns the
  // reply to send back. Otherwise it returns 0.
  const char* receive(char c, uint32_t nowMs) {
    if (c != '\n' && c != '\r') {
      if (lineLength_ < sizeof(line_)) {
        line_[lineLength_++] = c;
      } else {
        lineTooLong_ = true;
      }
      return 0;
    }
    uint8_t length = lineLength_;
    bool tooLong = lineTooLong_;
    lineLength_ = 0;
    lineTooLong_ = false;
    if (length == 0 && !tooLong) return 0;  // blank line, or the second half of CR LF
    if (tooLong) return "ERR too long";
    return run(length, nowMs);
  }

  // Call this as often as possible. Returns the lines to press right now.
  uint8_t update(uint32_t nowMs) {
    if (!sending_ && queueCount_ > 0) {
      setOutput(0, nowMs);
      if (nowMs - releasedAtMs_ >= IDLE_BEFORE_TOKEN_MS) {
        tokenSteps(queue_[queueHead_], steps_);
        queueHead_ = (queueHead_ + 1) % QUEUE_SIZE;
        queueCount_--;
        sending_ = true;
        tokenStartMs_ = nowMs;
        stepIndex_ = 0;
      }
    }
    if (sending_) {
      uint32_t elapsed = nowMs - tokenStartMs_;
      while (stepIndex_ < TOKEN_STEPS && steps_[stepIndex_].atMs <= elapsed) {
        setOutput(steps_[stepIndex_].mask, nowMs);
        stepIndex_++;
      }
      if (stepIndex_ == TOKEN_STEPS) sending_ = false;
      return output_;
    }
    if (queueCount_ == 0) {
      if (held_ != 0 && nowMs - lastCommandMs_ >= WATCHDOG_MS) held_ = 0;
      setOutput(held_, nowMs);
    }
    return output_;
  }

  bool busy() const { return sending_ || queueCount_ > 0; }

 private:
  const char* run(uint8_t length, uint32_t nowMs) {
    char command = line_[0];
    if (command == '?' && length == 1) return VERSION_REPLY;
    if (command >= 'a' && command <= 'z') command -= 32;
    if (command != 'J' && command != 'T') return "ERR unknown command";
    int high = length == 3 ? hexDigit(line_[1]) : -1;
    int low = length == 3 ? hexDigit(line_[2]) : -1;
    if (high < 0 || low < 0) return "ERR expected two hex digits";
    uint8_t value = (uint8_t)((high << 4) | low);

    if (command == 'J') {
      if (value > ALL_LINES) return "ERR no such line";
      if (busy()) return "ERR busy sending a token";
      held_ = value;
      lastCommandMs_ = nowMs;
      return "OK";
    }
    if (value == 0) return "ERR token 00 is not sent";
    if (queueCount_ == QUEUE_SIZE) return "ERR queue full";
    queue_[(queueHead_ + queueCount_) % QUEUE_SIZE] = value;
    queueCount_++;
    held_ = 0;  // a token always starts from a released joystick
    return "OK";
  }

  static int hexDigit(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
  }

  void setOutput(uint8_t mask, uint32_t nowMs) {
    if (mask == 0 && output_ != 0) releasedAtMs_ = nowMs;
    output_ = mask;
  }

  uint8_t held_;            // what the last J command asked for
  uint8_t output_;          // what the pins show now
  uint32_t lastCommandMs_;
  uint32_t releasedAtMs_;   // when the output last went to nothing pressed
  char line_[3];
  uint8_t lineLength_;
  bool lineTooLong_;
  uint8_t queue_[QUEUE_SIZE];
  uint8_t queueHead_;
  uint8_t queueCount_;
  bool sending_;
  uint32_t tokenStartMs_;
  uint8_t stepIndex_;
  Step steps_[TOKEN_STEPS];
};

}  // namespace heystella

#endif
