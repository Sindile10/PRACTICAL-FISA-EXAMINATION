from datetime import date, timedelta
from pathlib import Path
import csv
from typing import Any

from quiz import (
    MINIMUM_PASS_MARK,
    QUIZ_SETTINGS,
    build_quiz_array,
    quiz_percentage,
    sort_by_quiz_mark,
    validate_quiz_mark,
)
from logic import FEE_SETTINGS, fee_for_learner, format_currency, total_fees_for_learners

APP_NAME = "LEARNER SUCCESS DESK"
REQUIRED_FIELDS = (
    "learner_id",
    "name",
    "program",
    "quiz_mark",
    "learner_type",
    "registered_on",
)
TEXT_FIELDS = ("learner_id", "name", "program", "learner_type")
FOLLOW_UP_DAYS = 7


def normalize_learner_type(value: str) -> tuple[str | None, str | None]:
    """Normalize a learner type and reject values outside the supported choices."""
    normalized = value.strip().title()
    if normalized in {"Standard", "Funded"}:
        return normalized, None
    return None, f"learner_type must be Standard or Funded; got {value!r}"


def classify_outcome(learner: dict[str, Any]) -> str:
    """Classify a validated learner as PASS or AT RISK."""
    mark = int(learner["quiz_mark"])
    if mark >= MINIMUM_PASS_MARK:
        return "PASS"
    elif mark >= 0:
        return "AT RISK"
    return "INVALID MARK"


def load_learners(csv_path: Path) -> tuple[list[dict[str, Any]], list[tuple[int, str]]]:
    """Read, clean, and validate learner records from a CSV file."""
    accepted: list[dict[str, Any]] = []
    rejected: list[tuple[int, str]] = []

    if not csv_path.exists():
        return accepted, [(0, f"file not found: {csv_path}")]
    if csv_path.stat().st_size == 0:
        return accepted, [(0, "file is empty; expected a header row")]

    try:
        with csv_path.open("r", newline="", encoding="utf-8-sig") as csv_file:
            reader = csv.DictReader(csv_file, skipinitialspace=True)
            if reader.fieldnames is None:
                return accepted, [(0, "missing header row")]

            missing_headers = [
                field
                for field in REQUIRED_FIELDS
                if field not in reader.fieldnames
                and not (field == "program" and "programme" in reader.fieldnames)
            ]
            if missing_headers:
                rejected.append((0, "missing header(s): " + ", ".join(missing_headers)))

            for row in reader:
                line_number = reader.line_num
                if None in row:
                    rejected.append((line_number, "too many values for CSV columns"))
                    continue

                cleaned = {
                    field: (row.get(field).strip() if isinstance(row.get(field), str) else "")
                    for field in REQUIRED_FIELDS
                    if field != "program"
                }
                program_value = row.get("program") or row.get("programme")
                cleaned["program"] = program_value.strip() if isinstance(program_value, str) else ""

                empty_fields = [field for field in REQUIRED_FIELDS if not cleaned[field]]
                if empty_fields:
                    rejected.append((line_number, "missing value(s): " + ", ".join(empty_fields)))
                    continue

                quiz_mark, quiz_error = validate_quiz_mark(cleaned["quiz_mark"])
                if quiz_error:
                    rejected.append((line_number, quiz_error))
                    continue
                assert quiz_mark is not None

                learner_type, type_error = normalize_learner_type(cleaned["learner_type"])
                if type_error:
                    rejected.append((line_number, type_error))
                    continue
                assert learner_type is not None

                date_text = cleaned["registered_on"]
                try:
                    registered_on = date.fromisoformat(date_text)
                    if registered_on.isoformat() != date_text:
                        raise ValueError
                except ValueError:
                    rejected.append((line_number, f"registered_on must use YYYY-MM-DD format; got {date_text!r}"))
                    continue

                learner: dict[str, Any] = {field: cleaned[field] for field in TEXT_FIELDS}
                learner["learner_type"] = learner_type
                learner["quiz_mark"] = quiz_mark
                learner["registered_on"] = registered_on
                learner["follow_up_on"] = registered_on + timedelta(days=FOLLOW_UP_DAYS)
                learner["percentage"] = quiz_percentage(quiz_mark)
                accepted.append(learner)
    except (OSError, csv.Error, UnicodeError) as error:
        rejected.append((0, f"could not read CSV: {error}"))

    return accepted, rejected


def search_learner(accepted: list[dict[str, Any]], learner_id: str) -> dict[str, Any] | None:
    """Find a learner by ID, ignoring surrounding whitespace and letter case."""
    wanted = learner_id.strip().lower()
    for learner in accepted:
        if str(learner["learner_id"]).lower() == wanted:
            return learner
    return None


def count_learners(csv_path: Path) -> int:
    """Return the number of valid learner records in a CSV file."""
    accepted, _ = load_learners(csv_path)
    return len(accepted)


def main() -> None:
    csv_path = Path(__file__).with_name("learners.csv")
    accepted, rejected = load_learners(csv_path)

    print(f"Application: {APP_NAME}")
    print("Application settings/rules:")
    for setting in QUIZ_SETTINGS:
        print(f"- {setting}")
    for setting in FEE_SETTINGS:
        print(f"- {setting}")
    print(f"Follow-up date: {FOLLOW_UP_DAYS} days after registration")

    print("\nAccepted learners:")
    pass_count = 0
    at_risk_count = 0
    for learner in accepted:
        outcome = classify_outcome(learner)
        fee = fee_for_learner(learner)
        if outcome == "PASS":
            pass_count += 1
        elif outcome == "AT RISK":
            at_risk_count += 1
        else:
            print(f"Unexpected quiz result for {learner['learner_id']}: {outcome}")
        print(
            f"- {learner['learner_id']}: {learner['name']} | {learner['program']} | "
            f"{learner['quiz_mark']}% | {outcome} | fee={format_currency(fee)} | "
            f"registered={learner['registered_on'].isoformat()} | "
            f"follow-up={learner['follow_up_on'].isoformat()}"
        )

    print("\nRejected records:")
    if rejected:
        for line_number, reason in rejected:
            location = f"Line {line_number}" if line_number else "File"
            print(f"- {location}: {reason}")
    else:
        print("- None")

    total_fees = total_fees_for_learners(accepted)
    programmes = {str(learner["program"]) for learner in accepted}
    print("\nSummary:")
    print(f"Accepted learners: {len(accepted)}; rejected records: {len(rejected)}")
    print(f"PASS: {pass_count}; AT RISK: {at_risk_count}")
    print("Distinct programmes: " + (", ".join(sorted(programmes)) if programmes else "None"))
    print(f"Total fees for accepted learners: {format_currency(total_fees)}")

    quiz_scores = build_quiz_array(accepted)
    print(f"Quiz score array: {quiz_scores.tolist()} (count={len(quiz_scores)}, total={sum(quiz_scores)})")
    print("Learners sorted by quiz mark (highest first):")
    for learner in sort_by_quiz_mark(accepted):
        print(f"- {learner['name']}: {learner['quiz_mark']}%")

    search_id = accepted[0]["learner_id"] if accepted else ""
    found = search_learner(accepted, search_id)
    if found:
        print(f"Search result for {search_id}: {found['name']} ({found['program']})")
    else:
        print(f"Search result for {search_id}: No learner found (no accepted learners to search).")


if __name__ == "__main__":
    main()
