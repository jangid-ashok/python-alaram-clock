#!/usr/bin/env python3
"""
alarm_clock.py
--------------
A pure Python, standard-library-only, CLI Alarm Clock.

Features:
- Prompts for an alarm time in HH:MM:SS (24-hour format) with validation.
- Live-updating single-line display of current time, alarm time, and countdown.
- If the requested time has already passed today, schedules it for tomorrow.
- When the alarm time is reached, prints a message and beeps repeatedly
  (winsound on Windows, terminal bell elsewhere) until the user presses Enter.
- Handles Ctrl+C gracefully at any point.

Compatible with Python 3.10+, no external dependencies.
"""

import sys
import time
import threading
import platform
from datetime import datetime, timedelta

# Platform-specific beep support is imported lazily inside beep() so that
# this script doesn't fail to import on platforms without winsound.


# --------------------------------------------------------------------------
# Input validation and parsing
# --------------------------------------------------------------------------
def parse_alarm_time(time_str: str) -> tuple[int, int, int]:
    """
    Parse and validate a time string in HH:MM:SS (24-hour) format.

    Returns a tuple of (hour, minute, second) if valid.
    Raises ValueError with a meaningful message if invalid.
    """
    time_str = time_str.strip()
    parts = time_str.split(":")

    if len(parts) != 3:
        raise ValueError("Time must be in HH:MM:SS format (e.g., 07:30:00).")

    hour_str, minute_str, second_str = parts

    # Ensure each part is purely numeric (rejects things like "7a", "-1", "1.5")
    for part, label in ((hour_str, "hour"), (minute_str, "minute"), (second_str, "second")):
        if not part.isdigit():
            raise ValueError(f"Invalid {label} value: '{part}'. Only digits are allowed.")

    hour, minute, second = int(hour_str), int(minute_str), int(second_str)

    if not (0 <= hour <= 23):
        raise ValueError("Hour must be between 00 and 23.")
    if not (0 <= minute <= 59):
        raise ValueError("Minute must be between 00 and 59.")
    if not (0 <= second <= 59):
        raise ValueError("Second must be between 00 and 59.")

    return hour, minute, second


def get_alarm_datetime_from_input() -> datetime:
    """
    Repeatedly prompt the user until a valid alarm time is entered.
    Determines whether the alarm should be set for today or tomorrow
    based on whether the time has already passed.
    """
    while True:
        try:
            user_input = input("Enter alarm time (HH:MM:SS, 24-hour format): ")
            hour, minute, second = parse_alarm_time(user_input)
        except ValueError as err:
            print(f"[Error] {err} Please try again.\n")
            continue

        now = datetime.now()
        alarm_dt = now.replace(hour=hour, minute=minute, second=second, microsecond=0)

        # Bonus: if the time has already passed today, roll over to tomorrow.
        if alarm_dt <= now:
            alarm_dt += timedelta(days=1)
            print(f"Alarm set for tomorrow at {alarm_dt.strftime('%H:%M:%S')}.\n")
        else:
            print(f"Alarm set for today at {alarm_dt.strftime('%H:%M:%S')}.\n")

        return alarm_dt


# --------------------------------------------------------------------------
# Beeping (cross-platform)
# --------------------------------------------------------------------------
def beep() -> None:
    """
    Emit a single beep sound.
    Uses winsound.Beep() on Windows, and the terminal bell ("\\a") as a
    cross-platform fallback on Linux/macOS.
    """
    system_name = platform.system()

    if system_name == "Windows":
        try:
            import winsound
            winsound.Beep(1000, 500)  # frequency=1000Hz, duration=500ms
        except Exception:
            # Fallback in the unlikely event winsound fails on Windows.
            print("\a", end="", flush=True)
    else:
        # Terminal bell works on most Linux/macOS terminals.
        print("\a", end="", flush=True)


def wait_for_enter(stop_event: threading.Event) -> None:
    """
    Runs in a background thread: blocks on input() waiting for the user
    to press Enter, then sets the stop_event to signal the beeping loop
    to stop.
    """
    try:
        input()  # Blocks until Enter is pressed (any text + Enter also works).
    except EOFError:
        # In case stdin is closed/unavailable, just stop after signalling.
        pass
    finally:
        stop_event.set()


def trigger_alarm() -> None:
    """
    Displays the wake-up message and beeps continuously until the user
    presses Enter to dismiss the alarm.
    """
    # Clear the live-display line before printing the alarm message.
    print("\r" + " " * 80 + "\r", end="", flush=True)
    print("⏰ Alarm! Wake up!")
    print("Press Enter to stop the alarm...")

    stop_event = threading.Event()
    listener_thread = threading.Thread(target=wait_for_enter, args=(stop_event,), daemon=True)
    listener_thread.start()

    # Keep beeping until the Enter key is pressed.
    while not stop_event.is_set():
        beep()
        # Wait briefly between beeps, but check frequently so Enter feels responsive.
        stop_event.wait(timeout=0.7)

    print("Alarm stopped. Have a great day!")


# --------------------------------------------------------------------------
# Live display / countdown loop
# --------------------------------------------------------------------------
def format_countdown(remaining: timedelta) -> str:
    """Format a timedelta as HH:MM:SS, clamping negative values to zero."""
    total_seconds = max(int(remaining.total_seconds()), 0)
    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def run_alarm_wait_loop(alarm_dt: datetime) -> None:
    """
    Continuously displays the current time, alarm time, and countdown
    on a single terminal line until the alarm time is reached.
    """
    alarm_time_str = alarm_dt.strftime("%H:%M:%S")

    while True:
        now = datetime.now()

        if now >= alarm_dt:
            # Time's up — break out to trigger the alarm.
            break

        remaining = alarm_dt - now
        countdown_str = format_countdown(remaining)
        current_time_str = now.strftime("%H:%M:%S")

        # \r returns the cursor to the start of the line so we overwrite
        # instead of printing new lines each second.
        line = (
            f"Current Time: {current_time_str} | "
            f"Alarm: {alarm_time_str} | "
            f"Remaining: {countdown_str}"
        )
        # Pad with spaces to overwrite any leftover characters from a
        # previous (potentially longer) line.
        print(f"\r{line}".ljust(80), end="", flush=True)

        time.sleep(1)

    trigger_alarm()


# --------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------
def main() -> None:
    """Program entry point: get alarm time from user, then wait and trigger."""
    print("=" * 50)
    print("           PYTHON CLI ALARM CLOCK")
    print("=" * 50)

    try:
        alarm_dt = get_alarm_datetime_from_input()
        run_alarm_wait_loop(alarm_dt)
    except KeyboardInterrupt:
        # Graceful handling of Ctrl+C at any point in the program.
        print("\n\nAlarm clock interrupted by user (Ctrl+C). Exiting gracefully.")
        sys.exit(0)


if __name__ == "__main__":
    main()
