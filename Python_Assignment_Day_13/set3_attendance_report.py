from dataclasses import dataclass, FrozenInstanceError


# 1 & 5: Learner and Course with __eq__, __hash__, @staticmethod, and @classmethod
class Learner:
    def __init__(self, learner_id: str, name: str):
        clean_id = learner_id.strip().upper()
        if not self.is_valid_learner_id(clean_id):
            raise ValueError(f"Invalid Learner ID: {learner_id!r}")
        self.learner_id = clean_id
        self.name = name.strip()

    @staticmethod
    def is_valid_learner_id(learner_id: str) -> bool:
        # Must start with 'L' followed by 3+ digits (e.g., L101)
        clean = learner_id.strip().upper()
        return len(clean) >= 4 and clean.startswith("L") and clean[1:].isdigit()

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> "Learner":
        return cls(learner_id=data["learner_id"], name=data["name"])

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Learner):
            return NotImplemented
        return self.learner_id == other.learner_id

    def __hash__(self) -> int:
        return hash(self.learner_id)

    def __repr__(self) -> str:
        return f"Learner({self.learner_id!r}, {self.name!r})"


class Course:
    def __init__(self, course_code: str, title: str):
        self.course_code = course_code.strip().upper()
        self.title = title.strip()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Course):
            return NotImplemented
        return self.course_code == other.course_code

    def __hash__(self) -> int:
        return hash(self.course_code)

    def __repr__(self) -> str:
        return f"Course({self.course_code!r}, {self.title!r})"


# 4: Immutable AttendanceRecord
@dataclass(frozen=True)
class AttendanceRecord:
    learner_id: str
    learner_name: str
    date: str
    status: str  # 'P' or 'A'


# 3: Line Parser & Validator
def parse_attendance_lines(raw_lines: list[str]) -> tuple[list[AttendanceRecord], list[str]]:
    valid_records: list[AttendanceRecord] = []
    errors: list[str] = []

    for line_no, raw in enumerate(raw_lines, start=1):
        line = raw.strip()
        if not line:
            continue

        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 4:
            errors.append(f"Line {line_no}: Expected 4 pipe-separated fields -> {raw!r}")
            continue

        lid, name, date_str, status = parts
        status = status.upper()

        if not Learner.is_valid_learner_id(lid):
            errors.append(f"Line {line_no}: Invalid learner ID {lid!r}")
        elif not name:
            errors.append(f"Line {line_no}: Missing learner name")
        elif len(date_str) != 10 or date_str[4] != "-" or date_str[7] != "-":
            errors.append(f"Line {line_no}: Invalid date format {date_str!r} (expected YYYY-MM-DD)")
        elif status not in {"P", "A"}:
            errors.append(f"Line {line_no}: Invalid status {status!r} (expected 'P' or 'A')")
        else:
            valid_records.append(AttendanceRecord(lid.upper(), name, date_str, status))

    return valid_records, errors


# 2: Report Generator using ljust, rjust, center, and format
def generate_attendance_report(course: Course, records: list[AttendanceRecord]) -> str:
    width = 62
    header_title = "BATCH ATTENDANCE SUMMARY".center(width)
    sub_title = f"{course.course_code} - {course.title}".center(width)
    sep = "=" * width
    thin_sep = "-" * width

    # Aggregate counts per Learner key
    stats: dict[Learner, dict[str, int]] = {}
    for rec in records:
        learner = Learner(rec.learner_id, rec.learner_name)
        if learner not in stats:
            stats[learner] = {"present": 0, "total": 0}
        stats[learner]["total"] += 1
        if rec.status == "P":
            stats[learner]["present"] += 1

    col_headers = (
        "ID".ljust(8)
        + "Learner Name".ljust(22)
        + "Present".rjust(10)
        + "Total".rjust(10)
        + "Rate".rjust(12)
    )

    rows = [sep, header_title, sub_title, sep, col_headers, thin_sep]
    for learner, counts in stats.items():
        pct = (counts["present"] / counts["total"]) * 100
        row = (
            learner.learner_id.ljust(8)
            + learner.name.ljust(22)
            + str(counts["present"]).rjust(10)
            + str(counts["total"]).rjust(10)
            + "{:.1f}%".format(pct).rjust(12)
        )
        rows.append(row)
    rows.append(sep)
    return "\n".join(rows)


if __name__ == "__main__":
    raw_feed = [
        "L101|Asha|2024-03-01|P",
        "L101|Asha|2024-03-02|P",
        "L102|Vikram|2024-03-01|A",
        "L102|Vikram|2024-03-02|P",
        "BAD_ID|Ravi|2024-03-01|P",      # Malformed ID
        "L103|Meera|2024/03/01|P",      # Malformed date
        "L104|Kiran|2024-03-01",         # Missing column
    ]

    records, malformed = parse_attendance_lines(raw_feed)
    py_course = Course("PY-101", "Python Foundations")

    # Task 1 & 5: Dictionary keys with custom __eq__/__hash__ and classmethod
    learner_from_dict = Learner.from_dict({"learner_id": "L101", "name": "Asha K."})
    course_registry = {(learner_from_dict, py_course): "Enrolled"}
    print("Dict lookup with equal Learner key:", course_registry[(Learner("L101", "Asha"), py_course)])

    # Task 2 & 3: Output report & malformed lines
    print("\n" + generate_attendance_report(py_course, records))
    print("\nMalformed Lines Reported:")
    for err in malformed:
        print(" -", err)

    # Task 4: Prove AttendanceRecord immutability
    try:
        records[0].status = "A"  # type: ignore
    except FrozenInstanceError as e:
        print(f"\nImmutability Check Passed: {e}")