// Tests for the dongle protocol, run on a computer.
//
//   c++ -std=c++11 -Wall -Wextra -Werror -I firmware/heystella firmware/test/test_protocol.cpp -o test_protocol
//   ./test_protocol            run the tests
//   ./test_protocol --dump     print the timing of every token, to compare with the host
//   ./test_protocol --trace T4A T10 ...   run commands through the real state machine, print every pin change
//   ./test_protocol --serve    act as a dongle on stdin and stdout, in real time

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "protocol.h"

using namespace heystella;

static int failures = 0;

#define CHECK(condition)                                                       \
  do {                                                                         \
    if (!(condition)) {                                                        \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                 \
      failures++;                                                              \
    }                                                                          \
  } while (0)

static std::string send(Dongle& dongle, const char* text, uint32_t now) {
  const char* reply = 0;
  for (const char* p = text; *p; p++) {
    const char* r = dongle.receive(*p, now);
    if (r) reply = r;
  }
  const char* r = dongle.receive('\n', now);
  if (r) reply = r;
  return reply ? reply : "";
}

struct Change {
  uint32_t at;
  uint8_t mask;
};

// Run the clock a millisecond at a time and note every change of the pins.
static std::vector<Change> run(Dongle& dongle, uint32_t from, uint32_t to, uint8_t& last) {
  std::vector<Change> changes;
  for (uint32_t now = from; now <= to; now++) {
    uint8_t mask = dongle.update(now);
    if (mask != last) {
      changes.push_back({now, mask});
      last = mask;
    }
  }
  return changes;
}

static void testJoystick() {
  Dongle d;
  CHECK(d.update(0) == 0);
  CHECK(send(d, "J14", 10) == "OK");
  CHECK(d.update(10) == (LEFT | FIRE));
  CHECK(send(d, "j00", 20) == "OK");
  CHECK(d.update(20) == 0);
  CHECK(send(d, "J1f", 30) == "OK");
  CHECK(d.update(30) == ALL_LINES);
}

static void testReplies() {
  Dongle d;
  CHECK(send(d, "?", 0) == VERSION_REPLY);
  CHECK(send(d, "X12", 0) == "ERR unknown command");
  CHECK(send(d, "J1", 0) == "ERR expected two hex digits");
  CHECK(send(d, "JZZ", 0) == "ERR expected two hex digits");
  CHECK(send(d, "J20", 0) == "ERR no such line");
  CHECK(send(d, "T00", 0) == "ERR token 00 is not sent");
  CHECK(send(d, "J123456", 0) == "ERR too long");
  CHECK(send(d, "J01", 0) == "OK");  // recovers after a long line
  CHECK(d.update(0) == UP);
}

static void testLineEndings() {
  Dongle d;
  const char* text = "J01\r\nJ02\r\n\n\n";
  int replies = 0;
  for (const char* p = text; *p; p++) {
    if (d.receive(*p, 0)) replies++;
  }
  CHECK(replies == 2);
  CHECK(d.update(0) == DOWN);
}

static void testWatchdog() {
  Dongle d;
  send(d, "J04", 1000);
  CHECK(d.update(1000 + WATCHDOG_MS - 1) == LEFT);
  CHECK(d.update(1000 + WATCHDOG_MS) == 0);

  // A repeat of the same state keeps it alive.
  Dongle e;
  send(e, "J04", 1000);
  send(e, "J04", 4000);
  CHECK(e.update(1000 + WATCHDOG_MS) == LEFT);
  CHECK(e.update(4000 + WATCHDOG_MS) == 0);
}

static void testWatchdogAcrossClockWrap() {
  // millis() wraps to zero after about 49 days.
  Dongle d;
  uint32_t start = 0xFFFFFFFFu - 1000;
  send(d, "J08", start);
  CHECK(d.update(start + 2000) == RIGHT);            // the clock has wrapped here
  CHECK(d.update(start + WATCHDOG_MS) == 0);
}

static void testTokenTiming() {
  Dongle d;
  uint8_t last = 0;
  d.update(0);
  CHECK(send(d, "T4A", 500) == "OK");
  std::vector<Change> c = run(d, 500, 1000, last);
  uint8_t low = RIGHT | DOWN;  // A is 1010: right and down
  CHECK(c.size() == 8);
  if (c.size() == 8) {
    uint32_t t = c[0].at;
    CHECK(t == 500);  // the lines were already idle for over 100 ms
    CHECK(c[0].mask == LEFT);
    CHECK(c[1].at == t + 5 && c[1].mask == (LEFT | FIRE));
    CHECK(c[2].at == t + 55 && c[2].mask == LEFT);
    CHECK(c[3].at == t + 60 && c[3].mask == 0);
    CHECK(c[4].at == t + 110 && c[4].mask == low);
    CHECK(c[5].at == t + 115 && c[5].mask == (low | FIRE));
    CHECK(c[6].at == t + 165 && c[6].mask == low);
    CHECK(c[7].at == t + 170 && c[7].mask == 0);
  }
  CHECK(!d.busy());
}

static void testTokenWaitsForAReleasedJoystick() {
  Dongle d;
  uint8_t last = 0;
  send(d, "J04", 1000);
  run(d, 1000, 1010, last);
  CHECK(last == LEFT);
  send(d, "T10", 1010);
  std::vector<Change> c = run(d, 1010, 1500, last);
  CHECK(c.size() >= 2);
  if (c.size() >= 2) {
    CHECK(c[0].at == 1010 && c[0].mask == 0);               // lets go first
    CHECK(c[1].at == 1010 + IDLE_BEFORE_TOKEN_MS);          // then waits out the gap
    CHECK(c[1].mask == UP);                                 // high half of $10 is 1
  }
  CHECK(last == 0);  // and the old held state does not come back
}

static void testTokensQueueWithAGapBetween() {
  Dongle d;
  uint8_t last = 0;
  d.update(0);
  CHECK(send(d, "T11", 500) == "OK");
  CHECK(send(d, "T22", 500) == "OK");
  CHECK(send(d, "J01", 500) == "ERR busy sending a token");
  std::vector<Change> c = run(d, 500, 1500, last);
  CHECK(c.size() == 16);
  if (c.size() == 16) {
    CHECK(c[7].at == 670 && c[7].mask == 0);
    CHECK(c[8].at == 770 && c[8].mask == DOWN);  // 100 ms after the first one ended
  }
  CHECK(send(d, "J01", 1500) == "OK");
}

static void testQueueFull() {
  Dongle d;
  for (int i = 0; i < QUEUE_SIZE; i++) CHECK(send(d, "T33", 0) == "OK");
  CHECK(send(d, "T33", 0) == "ERR queue full");
}

static void testNeverOppositesExceptInTokens() {
  // In a token the game needs all sixteen patterns, so left and right can be
  // down together. Fire only changes while the directions are steady.
  for (int token = 1; token < 256; token++) {
    Step steps[TOKEN_STEPS];
    tokenSteps((uint8_t)token, steps);
    uint8_t previous = 0;
    for (int i = 0; i < TOKEN_STEPS; i++) {
      if ((steps[i].mask & FIRE) != (previous & FIRE)) {
        CHECK((steps[i].mask & ~FIRE) == (previous & ~FIRE));
      }
      previous = steps[i].mask;
    }
    CHECK(previous == 0);
  }
}

static int dump() {
  for (int token = 0; token < 256; token++) {
    Step steps[TOKEN_STEPS];
    tokenSteps((uint8_t)token, steps);
    for (int i = 0; i < TOKEN_STEPS; i++) {
      std::printf("%d %d %d\n", token, steps[i].atMs, steps[i].mask);
    }
  }
  return 0;
}

// Feed commands 300 ms apart through the real state machine. Print "ms mask".
static int trace(int count, char** commands) {
  Dongle d;
  uint8_t last = 0;
  uint32_t now = 0;
  for (int i = 0; i < count; i++) {
    send(d, commands[i], now);
    std::vector<Change> c = run(d, now, now + 299, last);
    for (size_t k = 0; k < c.size(); k++) std::printf("%u %d\n", c[k].at, c[k].mask);
    now += 300;
  }
  return 0;
}

#if defined(__unix__) || defined(__APPLE__)
#include <poll.h>
#include <time.h>
#include <unistd.h>

static uint32_t clockMs() {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (uint32_t)(ts.tv_sec * 1000u + ts.tv_nsec / 1000000u);
}

// Be a dongle: commands in on stdin, replies out on stdout, pin changes on stderr.
static int serve() {
  Dongle d;
  uint8_t last = 0;
  struct pollfd in = {0, POLLIN, 0};
  for (;;) {
    if (poll(&in, 1, 1) > 0) {
      char c;
      ssize_t n = read(0, &c, 1);
      if (n <= 0) return 0;
      const char* reply = d.receive(c, clockMs());
      if (reply) {
        std::string line = std::string(reply) + "\r\n";
        if (write(1, line.data(), line.size()) < 0) return 1;
      }
    }
    uint8_t mask = d.update(clockMs());
    if (mask != last) {
      std::fprintf(stderr, "pins %02X\n", mask);
      last = mask;
    }
  }
}
#else
static int serve() { return 1; }
#endif

int main(int argc, char** argv) {
  if (argc > 1 && std::strcmp(argv[1], "--dump") == 0) return dump();
  if (argc > 1 && std::strcmp(argv[1], "--trace") == 0) return trace(argc - 2, argv + 2);
  if (argc > 1 && std::strcmp(argv[1], "--serve") == 0) return serve();

  testJoystick();
  testReplies();
  testLineEndings();
  testWatchdog();
  testWatchdogAcrossClockWrap();
  testTokenTiming();
  testTokenWaitsForAReleasedJoystick();
  testTokensQueueWithAGapBetween();
  testQueueFull();
  testNeverOppositesExceptInTokens();

  if (failures) {
    std::printf("%d checks failed\n", failures);
    return 1;
  }
  std::printf("all firmware protocol tests pass\n");
  return 0;
}
