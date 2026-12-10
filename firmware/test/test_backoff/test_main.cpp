#include <unity.h>

#include "backoff.h"

void setUp(void) {}

void tearDown(void) {}

void test_first_failure_waits_one_second_and_uses_injected_time(void) {
  Backoff backoff;
  backoff.failed(1000);

  TEST_ASSERT_EQUAL_UINT32(1000, backoff.waitMs);
  TEST_ASSERT_FALSE(backoff.due(1999));
  TEST_ASSERT_TRUE(backoff.due(2000));
}

void test_failures_double_and_cap_at_sixty_seconds(void) {
  Backoff backoff;
  const uint32_t expected[] = {1000, 2000, 4000, 8000, 16000, 32000, 60000, 60000};
  uint32_t now = 0;

  for (uint32_t expectedWait : expected) {
    backoff.failed(now);
    TEST_ASSERT_EQUAL_UINT32(expectedWait, backoff.waitMs);
    now += expectedWait;
  }
}

void test_reset_makes_the_next_attempt_due(void) {
  Backoff backoff;
  backoff.failed(5000);
  TEST_ASSERT_FALSE(backoff.due(5000));

  backoff.reset();

  TEST_ASSERT_EQUAL_UINT32(0, backoff.waitMs);
  TEST_ASSERT_TRUE(backoff.due(5000));
  TEST_ASSERT_TRUE(backoff.due(6000));
}

int main(int argc, char **argv) {
  (void)argc;
  (void)argv;
  UNITY_BEGIN();
  RUN_TEST(test_first_failure_waits_one_second_and_uses_injected_time);
  RUN_TEST(test_failures_double_and_cap_at_sixty_seconds);
  RUN_TEST(test_reset_makes_the_next_attempt_due);
  return UNITY_END();
}
