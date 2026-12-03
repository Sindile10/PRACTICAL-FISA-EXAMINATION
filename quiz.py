from array import array

PASS_MARK = 60
MINIMUM_PASS_MARK = 60

# Quiz instructions
QUIZ_SETTINGS = (
    "You need 60% or more to pass.",
    "Enter a mark between 0 and 100."
)

def validate_quiz_mark(value):

    mark = str(value).strip()

    try:
        mark = int(mark)
    except ValueError:
        return None, "Please enter a whole number."

    if mark < 0 or mark > 100:
        return None, "The mark must be between 0 and 100."

    return mark, None

def quiz_percentage(mark):
    return int(mark)

def build_quiz_array(learners):

    marks = []

    for learner in learners:
        mark = int(learner["quiz_mark"])
        marks.append(mark)

    return array("i", marks)

def sort_by_quiz_mark(learners):

    sorted_learners = sorted(
        learners,
        key=lambda learner: int(learner["quiz_mark"]),
        reverse=True
    )

    return sorted_learners.
