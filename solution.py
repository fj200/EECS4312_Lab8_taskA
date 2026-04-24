## Student Name:
## Student ID:

"""
Task A: Appointment Timeslot Recommender (Stub)

In this lab, you will design and implement an Appointment Slot Recommender using an LLM assistant
as your primary programming collaborator.

You are asked to implement a Python module that recommends available meeting slots within a
defined working window.

The system must:
  • Accept working hours (start and end time).
  • Accept a list of existing busy intervals.
  • Accept a required meeting duration.
  • Accept an optional buffer time between meetings.
  • Optionally restrict suggestions to a candidate time window.
  • Return chronologically ordered appointment slots that satisfy all constraints.

The system must ensure that:
  • Suggested slots fall within working hours.
  • Suggested slots do not overlap busy intervals.
  • Buffer time is respected when evaluating availability.
  • Output ordering is deterministic under identical inputs.

The module must preserve the following invariants:
  • Returned slots must be at least as long as the required duration.
  • No returned slot may violate buffer constraints.
  • The returned list must reflect the current system state.

The system must correctly handle non-trivial scenarios such as:
  • Adjacent busy intervals.
  • Very small gaps between meetings.
  • Buffers eliminating otherwise valid availability.
  • Overlapping or unsorted busy intervals.
  • A meeting duration longer than any available gap.
  • No availability within the working window.

Output:
  The output consists of the next N valid appointment suggestions in chronological order.
  Behavior must be deterministic under ties (if any).

See the lab handout for full requirements.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, time
from typing import List, Optional, Tuple


# ---------------- Data Models ----------------

@dataclass(frozen=True)
class TimeWindow:
    """
    A daily time window.
    Assumption (unless stated otherwise in handout): non-wrapping window where start < end.
    """
    start: time
    end: time


@dataclass(frozen=True)
class BusyInterval:
    """
    A busy interval on the given day.
    Invariant: start < end
    """
    start: time
    end: time


@dataclass(frozen=True)
class Slot:
    """
    A recommended appointment slot.

    start_time is a time-of-day within the working window.
    Deterministic ordering: sort by start_time ascending.
    """
    start_time: time


class InfeasibleSchedule(Exception):
    """Raised when no valid slots can be produced (if required by handout)."""
    pass


# ---------------- Core Function ----------------

def suggest_slots(
    day: date,
    working_hours: TimeWindow,
    busy_intervals: List[BusyInterval],
    duration: timedelta,
    n: int,
    buffer: timedelta = timedelta(0),
    candidate_window: Optional[TimeWindow] = None
) -> List[Slot]:

    # ---------- Validation ----------
    if working_hours.start >= working_hours.end:
        raise ValueError("Invalid working window")

    if duration <= timedelta(0):
        raise ValueError("Duration must be positive")

    if buffer < timedelta(0):
        raise ValueError("Buffer must be non-negative")

    if n <= 0:
        return []

    # ---------- Helpers ----------
    def to_dt(t: time) -> datetime:
        return datetime.combine(day, t)

    def clamp(start: datetime, end: datetime, window_start: datetime, window_end: datetime):
        return max(start, window_start), min(end, window_end)

    # ---------- Build working window ----------
    work_start = to_dt(working_hours.start)
    work_end = to_dt(working_hours.end)

    # Apply candidate window if present
    if candidate_window:
        cand_start = to_dt(candidate_window.start)
        cand_end = to_dt(candidate_window.end)

        if cand_start >= cand_end:
            return []

        work_start = max(work_start, cand_start)
        work_end = min(work_end, cand_end)

        if work_start >= work_end:
            return []

    # ---------- Normalize busy intervals ----------
    normalized = []

    for b in busy_intervals:
        if b.start >= b.end:
            continue  # skip invalid

        start = to_dt(b.start) - buffer
        end = to_dt(b.end) + buffer

        # clamp to working window
        start, end = clamp(start, end, work_start, work_end)

        if start < end:
            normalized.append((start, end))

    # sort + merge
    normalized.sort()
    merged = []

    for interval in normalized:
        if not merged:
            merged.append(interval)
        else:
            prev_start, prev_end = merged[-1]
            curr_start, curr_end = interval

            if curr_start <= prev_end:  # overlap or touch
                merged[-1] = (prev_start, max(prev_end, curr_end))
            else:
                merged.append(interval)

    # ---------- Find free intervals ----------
    free_intervals = []
    cursor = work_start

    for start, end in merged:
        if cursor < start:
            free_intervals.append((cursor, start))
        cursor = max(cursor, end)

    if cursor < work_end:
        free_intervals.append((cursor, work_end))

    # ---------- Generate slots ----------
    slots = []

    for free_start, free_end in free_intervals:
        current = free_start

        while current + duration <= free_end:
            slots.append(Slot(start_time=current.time()))

            if len(slots) >= n:
                return slots

            # move forward by duration (non-overlapping slots)
            current += duration

    return slots