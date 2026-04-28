from dataclasses import dataclass
from datetime import date, datetime, timedelta, time
from typing import List, Optional


# ---------------- Data Models ----------------

@dataclass(frozen=True)
class TimeWindow:
    start: time
    end: time


@dataclass(frozen=True)
class BusyInterval:
    start: time
    end: time


@dataclass(frozen=True)
class Slot:
    start_time: time


# ---------------- Helpers ----------------

def to_datetime(d: date, t: time) -> datetime:
    return datetime.combine(d, t)


def merge_intervals(intervals: List[BusyInterval]) -> List[BusyInterval]:
    """Sort and merge overlapping intervals (deterministic preprocessing)."""
    if not intervals:
        return []

    intervals = sorted(intervals, key=lambda x: x.start)
    merged = [intervals[0]]

    for curr in intervals[1:]:
        last = merged[-1]
        if curr.start <= last.end:  # overlap or adjacency
            merged[-1] = BusyInterval(
                start=last.start,
                end=max(last.end, curr.end)
            )
        else:
            merged.append(curr)

    return merged


def add_buffer(intervals: List[BusyInterval], buffer: timedelta) -> List[BusyInterval]:
    """Expand intervals by buffer on both sides."""
    if buffer == timedelta(0):
        return intervals

    expanded = []
    for i in intervals:
        start_dt = datetime.combine(date.today(), i.start) - buffer
        end_dt = datetime.combine(date.today(), i.end) + buffer
        expanded.append(
            BusyInterval(
                start=start_dt.time(),
                end=end_dt.time()
            )
        )
    return expanded


def get_free_gaps(
    working: TimeWindow,
    busy: List[BusyInterval]
) -> List[tuple]:
    """Compute free time gaps between busy intervals."""
    start_dt = datetime.combine(date.today(), working.start)
    end_dt = datetime.combine(date.today(), working.end)

    busy = sorted(busy, key=lambda x: x.start)

    gaps = []
    cursor = start_dt

    for b in busy:
        b_start = datetime.combine(date.today(), b.start)
        b_end = datetime.combine(date.today(), b.end)

        if cursor < b_start:
            gaps.append((cursor, b_start))

        cursor = max(cursor, b_end)

    if cursor < end_dt:
        gaps.append((cursor, end_dt))

    return gaps


# ---------------- Main Function ----------------

def suggest_slots(
    day: date,
    working_hours: TimeWindow,
    busy_intervals: List[BusyInterval],
    duration: timedelta,
    n: int,
    buffer: timedelta = timedelta(0),
    candidate_window: Optional[TimeWindow] = None
) -> List[Slot]:

    # 1. Validate input
    if working_hours.start >= working_hours.end:
        return ["Invalid working hours"]

    if duration <= timedelta(0):
        return ["Invalid duration"]

    # 2. Normalize busy intervals
    busy = merge_intervals(busy_intervals)
    busy = add_buffer(busy, buffer)

    # 3. Apply candidate window restriction if provided
    if candidate_window:
        working = TimeWindow(
            start=max(working_hours.start, candidate_window.start),
            end=min(working_hours.end, candidate_window.end)
        )
    else:
        working = working_hours

    # 4. Compute free gaps
    gaps = get_free_gaps(working, busy)

    # 5. Extract valid slots
    valid_slots = []

    for start_dt, end_dt in gaps:
        current = start_dt

        while current + duration <= end_dt:
            valid_slots.append(Slot(start_time=current.time()))
            current += timedelta(minutes=1)  # fine-grained deterministic stepping

    # 6. Deterministic sorting (C1/C6)
    valid_slots.sort(key=lambda s: s.start_time)

    # 7. Limit results (R4 / AC3)
    result = valid_slots[:n]

    # 8. Explicit no-availability handling (C5 / AC5 revision)
    if not result:
        return ["No available slots within constraints"]

    return result