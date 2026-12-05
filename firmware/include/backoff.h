#ifndef BACKOFF_H
#define BACKOFF_H

#include <stdint.h>

// Exponential backoff between reconnect attempts: 1 s, 2 s, 4 s ... capped at 60 s.
// Time is injected by the caller so the timing logic can be tested on the host.
struct Backoff {
  uint32_t waitMs = 0;
  uint32_t lastAttempt = 0;

  bool due(uint32_t now) const { return now - lastAttempt >= waitMs; }

  void failed(uint32_t now) {
    lastAttempt = now;
    if (waitMs == 0) {
      waitMs = 1000;
    } else if (waitMs >= 30000) {
      waitMs = 60000;
    } else {
      waitMs *= 2;
    }
  }

  void reset() { waitMs = 0; }
};

#endif
