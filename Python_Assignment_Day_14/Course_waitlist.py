from dataclasses import dataclass
from datetime import datetime
from functools import total_ordering
import heapq
from typing import Iterator


@total_ordering
@dataclass
class Registration:
    learner_id: str
    name: str
    course: str
    is_senior: bool
    registered_at: datetime
    score: float
    completed_courses: set[str]

    # Comparator-style ordering for Task 3: by course, then score (desc), then name
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Registration):
            return NotImplemented
        return (self.course, -self.score, self.name) == (other.course, -other.score, other.name)

    def __lt__(self, other: "Registration") -> bool:
        return (self.course, -self.score, self.name) < (other.course, -other.score, other.name)


# --- 4. Generator-based Iterator (yields one batch at a time) ---
def batch_learners(learners: list[Registration], batch_size: int) -> Iterator[list[Registration]]:
    """Lazily yields slices of learners without building all batches in memory at once."""
    for i in range(0, len(learners), batch_size):
        yield learners[i : i + batch_size]


# --- Sample Data (includes duplicates) ---
raw_registrations = [
    Registration("L01", "Asha", "Python", True, datetime(2026, 10, 1, 10, 0), 92.5, {"Intro", "Git"}),
    Registration("L02", "Bala", "Python", False, datetime(2026, 10, 1, 9, 30), 88.0, {"Intro", "Git"}),
    Registration("L01", "Asha", "Python", True, datetime(2026, 10, 1, 10, 5), 92.5, {"Intro", "Git"}),  # Duplicate
    Registration("L03", "Chitra", "Python", True, datetime(2026, 10, 1, 9, 45), 95.0, {"Intro"}),      # Missing Git
    Registration("L04", "Deepak", "SQL", False, datetime(2026, 10, 1, 11, 0), 90.0, {"Intro", "Git"}),
    Registration("L05", "Elango", "SQL", True, datetime(2026, 10, 1, 11, 15), 90.0, {"Intro", "Git"}),
]

# --- 2. Remove Duplicate Registrations with a Set ---
seen: set[tuple[str, str]] = set()
unique_regs: list[Registration] = []
duplicates_removed = 0

for reg in raw_registrations:
    key = (reg.learner_id, reg.course)
    if key in seen:
        duplicates_removed += 1
    else:
        seen.add(key)
        unique_regs.append(reg)

print(f"Duplicates removed: {duplicates_removed} | Unique registrations: {len(unique_regs)}")

# --- 5. Eligibility Check with frozenset ---
PREREQUISITES = frozenset({"Intro", "Git"})  # Immutable set of required courses

eligible_regs: list[Registration] = []
print("\nPrerequisite Check:")
for reg in unique_regs:
    if PREREQUISITES.issubset(reg.completed_courses):
        eligible_regs.append(reg)
        print(f"  [ELIGIBLE]     {reg.name}")
    else:
        missing = PREREQUISITES - reg.completed_courses
        print(f"  [NOT ELIGIBLE] {reg.name} (Missing: {missing})")

# --- 1. Waitlist with heapq (Seniors first, then earlier registration) ---
# Priority tuple: (0 if senior else 1, registered_at, learner_id, reg)
waitlist_heap = []
for reg in eligible_regs:
    seniority_rank = 0 if reg.is_senior else 1
    heapq.heappush(waitlist_heap, (seniority_rank, reg.registered_at, reg.learner_id, reg))

print("\nWaitlist Promotion Order:")
promoted_roster: list[Registration] = []
while waitlist_heap:
    _, _, _, reg = heapq.heappop(waitlist_heap)
    promoted_roster.append(reg)
    role = "Senior" if reg.is_senior else "Junior"
    print(f"  Promoted: {reg.name:<8} | {role:<6} | {reg.registered_at.strftime('%H:%M')}")

# --- 3. Sort Roster: key function vs @total_ordering ---
roster_by_key = sorted(promoted_roster, key=lambda r: (r.course, -r.score, r.name))
roster_by_total_ordering = sorted(promoted_roster)  # Uses __lt__ from @total_ordering

print("\nFinal Roster (Course, Score Desc, Name):")
for r in roster_by_key:
    print(f"  {r.course:<6} | Score: {r.score:<5} | {r.name}")

# --- 4. Lazy Batching with Generator ---
print("\nYielding Learners in Batches of 2:")
for batch_num, batch in enumerate(batch_learners(roster_by_key, batch_size=2), start=1):
    names = [r.name for r in batch]
    print(f"  Batch {batch_num}: {names}")