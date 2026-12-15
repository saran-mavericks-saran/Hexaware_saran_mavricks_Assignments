from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import Counter, defaultdict
from operator import attrgetter
import heapq


@dataclass
class Ticket:
    ticket_no: int
    user: str
    summary: str
    category: str
    priority: int  # Higher number = higher priority (e.g., 5 is urgent, 1 is low)
    created_at: datetime
    resolved: bool = False


# --- 5. Custom Iterator for Unresolved Tickets ---
class UnresolvedTicketIterator:
    """Loops through tickets and only returns the ones that are NOT resolved."""
    def __init__(self, tickets: list[Ticket]):
        self._tickets = tickets
        self._index = 0

    def __iter__(self):
        return self  # An iterator always returns itself

    def __next__(self) -> Ticket:
        while self._index < len(self._tickets):
            ticket = self._tickets[self._index]
            self._index += 1
            if not ticket.resolved:
                return ticket
        raise StopIteration  # Tells Python the loop is finished


# --- Generate 30 Sample Tickets (with some duplicates) ---
base_time = datetime(2026, 10, 14, 9, 0)
users = ["asha", "bala", "chitra", "deepak", "elango"]
categories = ["Network", "Software", "Hardware", "Access"]
summaries = [
    "VPN not connecting",
    "Laptop screen flickering",
    "Password reset needed",
    "Excel crashing on save",
    "Cannot access Git repo",
]

tickets: list[Ticket] = []
for i in range(1, 31):
    # Intentionally repeat some (user, summary) pairs to create duplicates
    user = users[i % len(users)]
    summary = summaries[i % len(summaries)]
    category = categories[i % len(categories)]
    priority = (i % 5) + 1  # Priorities 1 to 5
    created_at = base_time + timedelta(minutes=i * 5)
    resolved = (i % 4 == 0)  # Every 4th ticket is already resolved
    tickets.append(Ticket(i, user, summary, category, priority, created_at, resolved))

print(f"Total incoming tickets: {len(tickets)}")

# --- 1. Remove Duplicate Tickets (keep earliest) ---
# Sort by created_at first so the earliest ticket is always seen first
tickets_by_time = sorted(tickets, key=attrgetter("created_at"))
seen_pairs: set[tuple[str, str]] = set()
unique_tickets: list[Ticket] = []

for t in tickets_by_time:
    key = (t.user, t.summary)
    if key not in seen_pairs:
        seen_pairs.add(key)
        unique_tickets.append(t)

print(f"Unique tickets after de-duplication: {len(unique_tickets)}")

# --- 2. Sort by Priority (desc), Created Time (asc), Ticket No (asc) ---
# Using a lambda key function (negative priority sorts descending)
sorted_with_lambda = sorted(
    unique_tickets,
    key=lambda t: (-t.priority, t.created_at, t.ticket_no)
)

# Using operator.attrgetter (two-pass stable sort: asc keys first, then desc priority)
sorted_with_attrgetter = sorted(unique_tickets, key=attrgetter("created_at", "ticket_no"))
sorted_with_attrgetter.sort(key=attrgetter("priority"), reverse=True)

print("\nTop 3 Sorted Tickets:")
for t in sorted_with_lambda[:3]:
    print(f"  #{t.ticket_no} | P{t.priority} | {t.created_at.strftime('%H:%M')} | {t.user}: {t.summary}")

# --- 3. Work Queue with heapq (highest priority first, ties broken by time & ticket_no) ---
# Python's heapq is a min-heap (smallest item comes out first), so we negate priority!
work_queue = []
for t in unique_tickets:
    # Tuple structure: (-priority, created_at, ticket_no, ticket_object)
    heapq.heappush(work_queue, (-t.priority, t.created_at, t.ticket_no, t))

print("\nServing Top 3 Tickets from Priority Queue:")
for _ in range(3):
    _, _, _, next_ticket = heapq.heappop(work_queue)
    print(f"  Serving #{next_ticket.ticket_no} (Priority {next_ticket.priority}) - {next_ticket.summary}")

# --- 4. Counter & defaultdict Reports ---
category_counts = Counter(t.category for t in unique_tickets)
tickets_by_user: defaultdict[str, list[int]] = defaultdict(list)
for t in unique_tickets:
    tickets_by_user[t.user].append(t.ticket_no)

print("\nTickets per Category:", dict(category_counts))
print("Ticket Numbers per User:", dict(tickets_by_user))

# --- 5. Using the Custom Iterator ---
unresolved_count = sum(1 for _ in UnresolvedTicketIterator(unique_tickets))
print(f"\nUnresolved unique tickets: {unresolved_count}")