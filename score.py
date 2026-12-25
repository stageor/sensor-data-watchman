import csv

from database import open_database

data_name = "practice"

kinds = [
    "copy",
    "hole",
    "late",
    "wrong_clock",
    "impossible_value",
    "unknown_person",
    "second_app",
    "backwards",
]


def read_answers():
    with open(f"answers/{data_name}.csv") as answers_file:
        return list(csv.DictReader(answers_file))


def read_marked_rows():
    # only rows where checks found problem
    with open_database(data_name) as database:
        activity_rows = database.execute(
            "select person, file_day, time, problem from checked.activity_checked where problem is not null"
        ).fetchall()
        phone_rows = database.execute(
            "select person, file_day, start_time, problem from checked.phone_times_checked where problem is not null"
        ).fetchall()
    return activity_rows + phone_rows


def find_answers(answers_of_place, time):
    answers_at_this_time = []
    for answer in answers_of_place:
        if int(answer["first_time"]) <= time <= int(answer["last_time"]):
            answers_at_this_time.append(answer)
    return answers_at_this_time


answers = read_answers()
marked_rows = read_marked_rows()

# answers of same person and same day go together, then search is fast
answers_of_places = {}
found_rows = {}
for answer in answers:
    place = (int(answer["person"]), answer["file_day"])
    answers_of_places.setdefault(place, []).append(answer)
    found_rows[answer["mistake"]] = 0

good_rows_marked = 0
rows_with_other_name = 0
for person, file_day, time, problem in marked_rows:
    place = (person, str(file_day))
    answers_at_this_time = find_answers(answers_of_places.get(place, []), time)

    # here was no hidden mistake, so check marked good row
    if len(answers_at_this_time) == 0:
        good_rows_marked = good_rows_marked + 1
        continue

    right_name = False
    for answer in answers_at_this_time:
        if answer["kind"] == problem:
            found_rows[answer["mistake"]] = found_rows[answer["mistake"]] + 1
            right_name = True
    if not right_name:
        rows_with_other_name = rows_with_other_name + 1

print(f"{'kind':18} {'found':>8} {'rows found':>12} {'rows hidden':>12}")
all_found = 0
for kind in kinds:
    mistakes_found = 0
    mistakes_hidden = 0
    rows_found = 0
    rows_hidden = 0
    for answer in answers:
        if answer["kind"] == kind:
            mistakes_hidden = mistakes_hidden + 1
            rows_hidden = rows_hidden + int(answer["number_of_rows"])
            rows_found = rows_found + found_rows[answer["mistake"]]
            # mistake is found only when all its rows are found
            if found_rows[answer["mistake"]] == int(answer["number_of_rows"]):
                mistakes_found = mistakes_found + 1
    all_found = all_found + mistakes_found
    print(f"{kind:18} {mistakes_found:>2} of {mistakes_hidden} {rows_found:>12,} {rows_hidden:>12,}")

print()
print("mistakes found:      ", all_found, "of", len(answers))
print("rows with other name:", rows_with_other_name)
print("good rows marked:    ", good_rows_marked)
