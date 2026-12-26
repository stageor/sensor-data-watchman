import csv
import sys

from database import open_database

# word after score.py says which answers to use
data_name = "practice"
if len(sys.argv) > 1:
    data_name = sys.argv[1]

# left is kind of mistake that i hid, right is name that checks give
names_in_checks = {
    "copy": "copy",
    "hole": "hole",
    "late": "late",
    "wrong_clock": "wrong_clock",
    "impossible_value": "impossible_value",
    "unknown_person": "unknown_person",
    "second_app": "too_many_rows",
    "backwards": "backwards",
    # these two are only in exam
    "clock_few_hours": "wrong_clock",
    "stuck": "stuck",
}

# mistake is found when at least 90 of 100 rows are found
needed_share = 0.9


def read_answers():
    answers = []
    with open(f"answers/{data_name}.csv") as answers_file:
        for answer in csv.DictReader(answers_file):
            for column in ["person", "first_time", "last_time", "number_of_rows"]:
                answer[column] = int(answer[column])
            answer["rows_found"] = 0
            answers.append(answer)
    return answers


def read_marked_rows(database):
    # only rows where checks found problem
    activity_rows = database.execute(
        "select person, file_day, time, problem from checked.activity_checked where problem is not null"
    ).fetchall()
    phone_rows = database.execute(
        "select person, file_day, start_time, problem from checked.phone_times_checked where problem is not null"
    ).fetchall()
    return activity_rows + phone_rows


def score_rows(answers, marked_rows):
    # answers of same person and same day go together, then search is fast
    answers_of_places = {}
    for answer in answers:
        place = (answer["person"], answer["file_day"])
        answers_of_places.setdefault(place, []).append(answer)

    good_rows_marked = 0
    rows_with_other_name = 0
    for person, file_day, time, problem in marked_rows:
        place = (person, str(file_day))
        mistake_is_here = False
        right_name = False
        for answer in answers_of_places.get(place, []):
            if answer["first_time"] <= time <= answer["last_time"]:
                mistake_is_here = True
                if names_in_checks[answer["kind"]] == problem:
                    answer["rows_found"] = answer["rows_found"] + 1
                    right_name = True

        if not mistake_is_here:
            good_rows_marked = good_rows_marked + 1
        elif not right_name:
            rows_with_other_name = rows_with_other_name + 1

    # when app runs two times, i can not say which row is first one and which is second
    # so i only count. when checks mark more rows than i added, rest are good rows
    for answer in answers:
        if answer["rows_found"] > answer["number_of_rows"]:
            good_rows_marked = good_rows_marked + answer["rows_found"] - answer["number_of_rows"]
            answer["rows_found"] = answer["number_of_rows"]

    return good_rows_marked, rows_with_other_name


def score_holes(answers, holes):
    # rows with wrong clock or wrong person are missing in their real place, so they leave hole too
    places_with_missing_rows = set()
    for answer in answers:
        if answer["kind"] in ("wrong_clock", "clock_few_hours"):
            places_with_missing_rows.add((answer["person"], answer["file_day"]))
        if answer["kind"] == "unknown_person":
            real_person = int(answer["remark"].split()[-1])
            places_with_missing_rows.add((real_person, answer["file_day"]))

    holes_from_other_mistakes = 0
    wrong_holes = 0
    for person, day, start_time, end_time in holes:
        hidden_hole = None
        for answer in answers:
            # hole can go over midnight, so only person and time must fit
            if answer["kind"] == "hole" and answer["person"] == person:
                if start_time < answer["last_time"] and end_time > answer["first_time"]:
                    hidden_hole = answer

        if hidden_hole is not None:
            first_time = max(start_time, hidden_hole["first_time"])
            last_time = min(end_time, hidden_hole["last_time"])
            share = (last_time - first_time) / (hidden_hole["last_time"] - hidden_hole["first_time"])
            hidden_hole["rows_found"] = hidden_hole["rows_found"] + round(share * hidden_hole["number_of_rows"])
        elif (person, str(day)) in places_with_missing_rows:
            holes_from_other_mistakes = holes_from_other_mistakes + 1
        else:
            wrong_holes = wrong_holes + 1

    return holes_from_other_mistakes, wrong_holes


if __name__ == "__main__":
    answers = read_answers()
    with open_database(data_name) as database:
        marked_rows = read_marked_rows(database)
        holes = database.execute("select person, real_day, start_time, end_time from checked.holes").fetchall()
        rows_in_all = database.execute("select count(*) from checked.activity_checked").fetchone()[0]

    good_rows_marked, rows_with_other_name = score_rows(answers, marked_rows)
    holes_from_other_mistakes, wrong_holes = score_holes(answers, holes)

    print(f"{'kind':18} {'found':>8} {'rows found':>12} {'rows hidden':>12}")
    all_found = 0
    for kind in names_in_checks:
        mistakes_found = 0
        mistakes_hidden = 0
        rows_found = 0
        rows_hidden = 0
        for answer in answers:
            if answer["kind"] == kind:
                mistakes_hidden = mistakes_hidden + 1
                rows_hidden = rows_hidden + answer["number_of_rows"]
                rows_found = rows_found + answer["rows_found"]
                if answer["rows_found"] >= needed_share * answer["number_of_rows"]:
                    mistakes_found = mistakes_found + 1
        # practice has not all kinds
        if mistakes_hidden == 0:
            continue
        all_found = all_found + mistakes_found
        print(f"{kind:18} {mistakes_found:>2} of {mistakes_hidden} {rows_found:>12,} {rows_hidden:>12,}")

    print()
    print("mistakes found:           ", all_found, "of", len(answers))
    print("rows with other name:     ", rows_with_other_name)
    print("good rows marked:         ", good_rows_marked, "of", f"{rows_in_all:,}")
    print("holes from other mistakes:", holes_from_other_mistakes)
    print("wrong holes:              ", wrong_holes)
