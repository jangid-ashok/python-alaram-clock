# CLI Alarm Clock (Python)

A pure Python, standard-library-only, command-line alarm clock — built as a
timed take-home exercise for a Senior Software Engineer role, with an explicit
focus on how requirements were scoped, how AI tooling was directed and
reviewed, and why specific design tradeoffs were made under a 30-minute
constraint.

---

## 1. The Brief (as given)

> Build an alarm clock as a Python CLI application. CLI only, no web UI, no
> React, no database. No detailed spec — decide what to build with the time
> you have.

No feature list was provided on purpose. The first job wasn't to write code —
it was to turn an open-ended prompt into a scoped, defensible spec in the time
available, then execute against it.

---

## 2. Requirements Refinement (AI-assisted)

Before writing any code, I used [Claude / ChatGPT — *edit to match what you
actually used*] to pressure-test the brief and turn it into an explicit spec.
The prompts I used, roughly in order:

1. *"Given this open-ended brief, what's the minimum viable feature set a
   senior engineer would be expected to ship in 30 minutes, and what would be
   considered 'nice to have but out of scope'?"*
2. *"What are the realistic edge cases for a CLI alarm clock — invalid input,
   cross-platform sound, time already passed, Ctrl+C — that a reviewer would
   specifically look for?"*
3. *"Propose a function-level design (not full code yet) so I can review the
   architecture before implementation."*

This surfaced a short, deliberate scope:

**In scope (must-have):**
- Accept an alarm time in `HH:MM:SS` (24-hour) with strict input validation.
- Live-updating single-line display of current time vs. alarm time (no log
  spam).
- Cross-platform beep on trigger (Windows `winsound`, POSIX terminal bell).
- Graceful `Ctrl+C` handling anywhere in the program.
- Zero third-party dependencies — standard library only.

**Explicitly out of scope (and why):**
- Persistence / multiple alarms / snooze — no spec called for it, and a
  database was explicitly excluded. Adding it would have traded a working,
  well-tested core for an untested, half-built extra.
- GUI/web — explicitly excluded by the brief.
- Config files / argparse flags — nice-to-have, cut to protect time spent on
  correctness and edge cases.

**Stretch goals (added because they were cheap and high-value):**
- Live countdown (`HH:MM:SS` remaining).
- Auto-rollover to "tomorrow" if the requested time has already passed today.

This scoping step is the part I'd want a reviewer to see: saying no to
features (multi-alarm, persistence) was as much a decision as saying yes to
the countdown and rollover.

---

## 3. Design

### 3.1 Architecture

Single-file script, organized into small, independently testable functions —
deliberately not over-engineered into classes/modules for a script this size,
but structured so it *could* be split cleanly if it grew (e.g. into
`validation.py`, `alarm.py`, `display.py`).

```
parse_alarm_time()          -> pure function, validates "HH:MM:SS" string
get_alarm_datetime_from_input() -> input loop + "today vs tomorrow" logic
run_alarm_wait_loop()       -> live display + countdown, polls once/sec
beep()                      -> platform-detected sound
wait_for_enter()            -> background thread, unblocks on Enter
trigger_alarm()             -> message + beep loop until Enter pressed
main()                      -> orchestration + top-level Ctrl+C handling
```

### 3.2 Key design decisions and tradeoffs

| Decision | Reasoning |
|---|---|
| Poll once per second with `time.sleep(1)` instead of a precise scheduler | Alarm precision to the second is the actual requirement; a busy-loop or `sched` module adds complexity with no user-visible benefit here. |
| Use `\r` + line padding instead of `curses` or a TUI library | Requirement was "no external frameworks." `curses` is stdlib but overkill and non-portable to Windows without extra handling; `\r` overwrite is simple, portable, and meets the spec. |
| Background thread for "press Enter to stop," not a blocking `input()` in the main beep loop | `input()` blocks. Beeping needs to continue *while* waiting for Enter, so listening for Enter has to happen concurrently. A daemon thread + `threading.Event` keeps this simple without async complexity. |
| Reject invalid time strings early with specific error messages per field | A reviewer explicitly called out wanting to see validation quality, not just a happy path. |
| Auto-roll to tomorrow if time has passed | Small addition, directly asked for in spec-refinement as a common real-world expectation of "set an alarm for 7:30" after 7:30 has already passed. |
| No third-party libraries (e.g. `playsound`, `rich`) | Explicit constraint: "no external frameworks." `winsound` and `\a` cover the sound requirement without dependencies. |

### 3.3 AI usage during implementation

- I asked AI to draft the first full version against the spec above and the
  file-level design in §3.1.
- I then reviewed it line-by-line rather than accepting it as-is. Concrete
  changes I made based on that review:
  - Confirmed `winsound` is imported *lazily inside `beep()`*, not at module
    level — importing it unconditionally at the top would crash the script on
    Linux/macOS, since `winsound` doesn't exist there.
  - Verified the Enter-to-stop mechanism actually stops the beep loop instead
    of just suppressing output (checked the `threading.Event` is set and
    checked on every loop iteration, not just once).
  - Checked that `KeyboardInterrupt` is caught at the top level in `main()`
    so Ctrl+C is handled gracefully during input, the wait loop, *and* the
    beep loop, not just one of them.
  - Manually tested invalid inputs (`"25:00:00"`, `"7:30"`, `"ab:cd:ef"`,
    empty string) to confirm each produces a specific, correct error message
    rather than a raw traceback.
  - Ran it past midnight rollover manually (setting a near-future time,
    letting it fire) to confirm the countdown and trigger both behave
    correctly at the boundary.

---

## 4. Features

- ✅ Prompts for alarm time (`HH:MM:SS`, 24-hour), with strict validation.
- ✅ Live-updating current time / alarm time / countdown on a single line.
- ✅ Auto-schedules for tomorrow if the entered time has already passed
  today.
- ✅ On trigger: prints `⏰ Alarm! Wake up!` and beeps continuously
  (`winsound.Beep` on Windows, terminal bell elsewhere) until Enter is
  pressed.
- ✅ Graceful Ctrl+C handling at any stage.
- ✅ Zero dependencies — Python 3.10+ standard library only.

---

## 5. Usage

```bash
python3 alarm_clock.py
```

Example session:

```
==================================================
           PYTHON CLI ALARM CLOCK
==================================================
Enter alarm time (HH:MM:SS, 24-hour format): 07:30:00
Alarm set for tomorrow at 07:30:00.

Current Time: 23:58:12 | Alarm: 07:30:00 | Remaining: 07:31:48
```

When the alarm fires:

```
⏰ Alarm! Wake up!
Press Enter to stop the alarm...
```//with repeated beeps until Enter is pressed.

**Note:** Run this in an actual terminal (not a notebook cell / plain code
runner) — `input()`, the live-updating `\r` line, and the beep both require a
real interactive terminal session.

---

## 6. Testing / Validation Performed

Manual testing covered:
- Valid time in the future (today) → correct countdown, correct trigger.
- Valid time already passed today → correctly rolls to tomorrow with the
  message shown.
- Invalid formats: `"25:00:00"`, `"12:60:00"`, `"12:00:60"`, `"7:30"`,
  `"ab:cd:ef"`, `""` → each rejected with a specific, correct message; loop
  re-prompts without crashing.
- Ctrl+C during: the initial input prompt, the live countdown loop, and the
  beep loop → all exit cleanly via a single top-level handler, no traceback.
- Cross-platform beep path manually inspected (not runnable on Windows in
  this environment) — `winsound` import is isolated so it degrades safely
  and doesn't affect POSIX behavior.

Not covered (acknowledged limitation, out of scope for 30 minutes):
automated unit tests. Given more time, `parse_alarm_time()` and the
today/tomorrow rollover logic in `get_alarm_datetime_from_input()` are the two
functions I'd prioritize for `pytest` coverage first, since they're pure
logic with clear inputs/outputs.

---

## 7. What I'd Add With More Time

- Unit tests (`pytest`) for parsing and rollover logic.
- Optional `argparse` support to pass the alarm time as a CLI flag
  (`--time 07:30:00`) for non-interactive use.
- Multiple/recurring alarms (would need a small in-memory scheduler, still no
  DB).
- Snooze option on Enter vs. a dedicated "stop" key.

---

## 8. Requirements

- Python 3.10+
- No external packages (standard library only: `sys`, `time`, `threading`,
  `platform`, `datetime`, and `winsound` on Windows only)

---

## 9. File

- `alarm_clock.py` — the complete application.
