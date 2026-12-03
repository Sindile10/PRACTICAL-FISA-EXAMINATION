"""Business rules and learner classes for Learner Success Desk."""
from datetime import date, timedelta

SETTINGS = ("PASS_MARK", 60, "FOLLOW_UP_DAYS", 14)
STANDARD_FEE = 500.00
FUNDED_FEE = 250.00


def normalise_and_validate(row):
    """Return (clean_record, error). Invalid rows are rejected with a reason."""

    try:
        learner_id = str(row.get("learner_id", row.get("id", ""))).strip()
        name = str(row.get("name", "")).strip()
        programme = str(row.get("programme", "")).strip()
        learner_type = str(row.get("learner_type", "")).strip().title()
        mark_text = str(row.get("quiz_mark", row.get("mark", ""))).strip()
        reg_text = str(row.get("registration_date", "")).strip()

        if not learner_id:
            raise ValueError("Learner ID is required")

        if not name:
            raise ValueError("Learner's name is required")

        if not programme:
            raise ValueError("Learner's programme is required")

        if learner_type not in ("Standard", "Funded"):
            raise ValueError("Learner must be Standard or Funded")

        if not mark_text:
            raise ValueError("Quiz marks are required")

        try:
            mark = int(mark_text)
        except (ValueError, TypeError):
            raise ValueError("Quiz marks must be in a whole number")

        if str(mark) != mark_text and not (mark_text.startswith("+") and str(mark) == mark_text[1:]):
            raise ValueError("Quiz marks must be in a whole number")

        if not 0 <= mark <= 100:
            raise ValueError("Quiz marks must be between 0 and 100")

        registration_date = date.fromisoformat(reg_text)

        if registration_date.isoformat() != reg_text:
            raise ValueError("Date must use YYYY-MM-DD format.")

        return {
            "learner_id": learner_id,
            "name": name,
            "programme": programme,
            "quiz_mark": mark,
            "learner_type": learner_type,
            "registration_date": registration_date.isoformat(),
            "follow_up_date": (registration_date + timedelta(days=SETTINGS[3])).isoformat(),
        }, None
    except (ValueError, TypeError) as exc:
        return None, str(exc)


def calculate_outcome(mark):
    """Return PASS or AT RISK for a validated mark."""
    if not isinstance(mark, int) or isinstance(mark, bool) or not 0 <= mark <= 100:
        raise ValueError("Mark must be a whole number from 0 to 100.")
    if mark >= SETTINGS[1]:
        return "PASS"
    return "AT RISK"


class Learner:
    def __init__(self, learner_id, name, programme, quiz_mark, registration_date):
        self.learner_id = str(learner_id)
        self.name = str(name).strip()
        self.programme = str(programme).strip()
        self._quiz_mark = None
        self.quiz_mark = quiz_mark
        self.registration_date = date.fromisoformat(str(registration_date))
        self.follow_up_date = self.registration_date + timedelta(days=SETTINGS[3])

    @property
    def quiz_mark(self):
        return self._quiz_mark

    @quiz_mark.setter
    def quiz_mark(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
            raise ValueError("Quiz mark must be a whole number from 0 to 100.")
        self._quiz_mark = value

    def calculate_fee(self):
        return STANDARD_FEE

    def outcome(self):
        return calculate_outcome(self.quiz_mark)


class FundedLearner(Learner):
    def calculate_fee(self):
        return FUNDED_FEE


def build_learner(record):
    cls = FundedLearner if record["learner_type"] == "Funded" else Learner
    return cls(record["learner_id"], record["name"], record["programme"],
               int(record["quiz_mark"]), record["registration_date"])


def summarise_records(records):
    """Polymorphic fee calculation and summary of accepted records."""
    pass_count = at_risk_count = 0
    total_fees = 0.0
    programmes = set()
    score_array_values = []
    for record in records:
        learner = build_learner(record)
        if learner.outcome() == "PASS":
            pass_count += 1
        else:
            at_risk_count += 1
        total_fees += learner.calculate_fee()
        programmes.add(record["programme"])
        score_array_values.append(learner.quiz_mark)
    return {
        "pass_count": pass_count,
        "at_risk_count": at_risk_count,
        "programmes": programmes,
        "total_fees": total_fees,
        "scores": score_array_values,
    }
