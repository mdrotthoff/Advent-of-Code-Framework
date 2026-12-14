# `src/aoc_framework/site/gate.py`

One gate serves every user and every thread: a caller reserves its slot under a lock, leaves the lock, and then waits for its slot, so waiting never blocks another caller from reserving the next slot. The gap is read on every call.

## `RequestGate(gap_provider, clock=time.monotonic, sleeper=time.sleep)`

Spaces calls at least the gap apart; `wait()` blocks until a request may be sent.

Source: docstring of `RequestGate`, `src/aoc_framework/site/gate.py:33-63`.

| case | given | params | expected | effects | tests | note |
| ---- | ----- | ------ | -------- | ------- | ----- | ---- |
| first_call | a new gate | any gap | the first call never waits | none | test_the_first_call_never_waits | happy |
| earlier_than_gap | a call sooner than the gap | gap g | waits exactly the remainder | sleeps | test_a_call_earlier_than_the_gap_waits_exactly_the_remainder | happy |
| later_than_gap | a call later than the gap | gap g | does not wait | none | test_a_call_later_than_the_gap_does_not_wait | happy |
| gap_read_each_call | a changed gap | provider changes | the new gap applies to the next call | none | test_the_gap_is_read_on_every_call | edge |
| zero_gap | gap 0 | 0 | never waits and never calls the sleeper | none | test_a_gap_of_zero_never_waits_and_never_calls_the_sleeper | boundary |
| alternating | alternating callers | any | share one gap | sleeps | test_alternating_callers_share_one_gap | edge |
| concurrent | concurrent callers | any | slots spaced by at least the gap | sleeps | test_concurrent_callers_get_slots_spaced_by_at_least_the_gap | edge |
| wait_outside_lock | a waiting caller | any | another thread can reserve a slot meanwhile | none | test_the_wait_happens_outside_the_lock_so_another_thread_can_reserve_a_slot | edge |
| defaults | no clock, no sleeper | defaults | the real monotonic clock and `time.sleep` | none | test_the_default_clock_and_sleeper_are_the_real_ones | boundary |
| two_accounts | GET and POST of two accounts | any | spaced by the gap | none | test_get_and_post_calls_of_two_accounts_are_spaced_by_the_gap | happy |
