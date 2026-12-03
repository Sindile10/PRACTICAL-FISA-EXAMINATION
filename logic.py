
from datetime import date, timedelta
from array import array

PASS_MARK = 60
FOLLOW_UP_DAYS = 14

STANDARD_FEE = 500.00
FUNDED_FEE = 250.00

def normalise_and_validate(row):

    try:
        learner_id = str(row.get("learner_id", row.get("id", ""))).strip()
        name = str(row.get("name", "")).strip()
        programme = str(row.get("programme", "")).strip()
        learner_type = str(row.get("learner_type", "")).strip().title()
        mark = str(row.get("quiz_mark", row.get("mark", ""))).strip()
        reg_date = str(row.get("registration_date", "")).strip()

        if learner_id == "":
            return None, "Learner ID is missing."

        if name == "":
            return None, "Learner name is missing."

        if programme == "":
            return None, "Programme is missing."

        if learner_type != "Standard" and learner_type != "Funded":
            return None, "Enter Standard or Funded."

        if mark == "":
            return None, "Quiz mark is missing."

        try:
            mark = int(mark)
        except ValueError:
            return None, "Quiz mark must be a whole number."

        if mark < 0 or mark > 100:
            return None, "Mark must be between 0 and 100."

        registration_date = date.fromisoformat(reg_date)
        follow_up = registration_date + timedelta(days=FOLLOW_UP_DAYS)

        learner = {
            "learner_id": learner_id,
            "name": name,
            "programme": programme,
            "quiz_mark": mark,
            "learner_type": learner_type,
            "registration_date": reg_date,
            "follow_up_date": follow_up.isoformat()
        }

        return learner, None

    except ValueError:
        return None, "Please enter a valid date using YYYY-MM-DD."


def calculate_outcome(mark):

    if mark >= PASS_MARK:
        return "PASS"
    else:
        return "AT RISK"

class Learner:

    def __init__(self, learner_id, name, programme, quiz_mark, registration_date):

        self.learner_id = learner_id
        self.name = name
        self.programme = programme

        self._quiz_mark = 0
        self.quiz_mark = quiz_mark

        self.registration_date = date.fromisoformat(registration_date)
        self.follow_up_date = self.registration_date + timedelta(days=14)

    @property
    def quiz_mark(self):
        return self._quiz_mark

    @quiz_mark.setter
    def quiz_mark(self, mark):

        if mark < 0 or mark > 100:
            raise ValueError("Mark must be between 0 and 100.")

        self._quiz_mark = mark

    def calculate_fee(self):
        return STANDARD_FEE

    def outcome(self):
        return calculate_outcome(self.quiz_mark)

class FundedLearner(Learner):

    def calculate_fee(self):
        return FUNDED_FEE


def build_learner(record):

    if record["learner_type"] == "Funded":

        learner = FundedLearner(
            record["learner_id"],
            record["name"],
            record["programme"],
            int(record["quiz_mark"]),
            record["registration_date"]
        )

    else:

        learner = Learner(
            record["learner_id"],
            record["name"],
            record["programme"],
            int(record["quiz_mark"]),
            record["registration_date"]
        )

    return learner

def summarise_records(records):

    pass_count = 0
    at_risk_count = 0
    total_fees = 0.0

    programmes = set()
    scores = array("i")

    for record in records:

        learner = build_learner(record)

        if learner.outcome() == "PASS":
            pass_count = pass_count + 1
        else:
            at_risk_count = at_risk_count + 1

        total_fees = total_fees + learner.calculate_fee()

        programmes.add(record["programme"])
        scores.append(learner.quiz_mark)

    results = {
        "pass_count": pass_count,
        "at_risk_count": at_risk_count,
        "programmes": programmes,
        "total_fees": total_fees,
        "scores": scores
    }

    return results.
