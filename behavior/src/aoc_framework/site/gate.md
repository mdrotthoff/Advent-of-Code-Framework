# `src/aoc_framework/site/gate.py`

One gate serves every user and every thread: a caller reserves its slot under a lock, leaves the lock, and then waits for its slot, so waiting never blocks another caller from reserving the next slot. The gap is read on every call.

## `RequestGate.__init__(gap_provider, clock, sleeper)`

Describes the gate; nothing is read and nobody waits yet.

Source: docstring of `RequestGate.__init__`, `src/aoc_framework/site/gate.py:34-51`; the private `_real_sleep` (`gate.py:25-27`) is folded in.

| case | given | expected | tests | note |
| ---- | ----- | -------- | ----- | ---- |
| defaults | no clock, no sleeper | the real monotonic clock and `_real_sleep`, which calls `time.sleep` at call time, so a test can replace `time.sleep` | test_the_default_clock_and_sleeper_are_the_real_ones | boundary |

## `RequestGate.wait()`

Spaces calls at least the gap apart; blocks until a request may be sent, and the first call never waits.

Source: docstring of `RequestGate.wait`, `src/aoc_framework/site/gate.py:54-63`.

| case | given | expected | effects | tests | note |
| ---- | ----- | -------- | ------- | ----- | ---- |
| first_call | a new gate | the first call never waits | none | test_the_first_call_never_waits | happy |
| earlier_than_gap | a call sooner than the gap | waits exactly the remainder | sleeps | test_a_call_earlier_than_the_gap_waits_exactly_the_remainder | happy |
| later_than_gap | a call later than the gap | does not wait | none | test_a_call_later_than_the_gap_does_not_wait | happy |
| gap_read_each_call | a changed gap | the new gap applies to the next call | none | test_the_gap_is_read_on_every_call | edge |
| zero_gap | gap 0 | never waits and never calls the sleeper | none | test_a_gap_of_zero_never_waits_and_never_calls_the_sleeper | boundary |
| alternating | alternating callers | share one gap | sleeps | test_alternating_callers_share_one_gap | edge |
| concurrent | concurrent callers | slots spaced by at least the gap | sleeps | test_concurrent_callers_get_slots_spaced_by_at_least_the_gap | edge |
| wait_outside_lock | a waiting caller | another thread can reserve a slot meanwhile | none | test_the_wait_happens_outside_the_lock_so_another_thread_can_reserve_a_slot | edge |
| two_accounts | GET and POST of two accounts | spaced by the gap | none | test_get_and_post_calls_of_two_accounts_are_spaced_by_the_gap | happy |
