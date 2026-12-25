import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

# practice uses only first part of study
# later days are for final exam, so i do not look at them while i build checks
last_practice_day = "2013-04-26"

sensor_names = ["activity", "phonelock", "phonecharge", "dark"]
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
mistakes_of_each_kind = 25

one_minute = 60
one_day = 24 * 60 * 60

# same start number gives same mistakes every time
dice = random.Random(3)


def add_days(day, number_of_days):
    moment = datetime.fromisoformat(day) + timedelta(days=number_of_days)
    return moment.strftime("%Y-%m-%d")


def find_midnight(day):
    moment = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("America/New_York"))
    return int(moment.timestamp())


def read_clean_days():
    clean_days = []
    with open("data/clean_days.csv") as clean_days_file:
        for line in csv.DictReader(clean_days_file):
            if line["day"] <= last_practice_day:
                clean_days.append((line["person"], line["day"]))
    return clean_days


def read_rows(day, sensor_name, people):
    rows = []
    day_file = Path("data/days") / day / f"{sensor_name}.csv"
    if day_file.exists():
        with open(day_file) as opened_file:
            lines = csv.reader(opened_file)
            next(lines)
            for person, first_number, second_number in lines:
                if person in people:
                    rows.append([person, int(first_number), int(second_number)])
    return rows


def write_rows(day, sensor_name, rows):
    column_names = ["person", "start_time", "end_time"]
    if sensor_name == "activity":
        column_names = ["person", "time", "activity"]

    day_folder = Path("data/practice/days") / day
    day_folder.mkdir(parents=True, exist_ok=True)
    with open(day_folder / f"{sensor_name}.csv", "w", newline="") as opened_file:
        writer = csv.writer(opened_file)
        writer.writerow(column_names)
        writer.writerows(rows)


def choose_places(clean_days):
    # each mistake gets its own person and day, so two mistakes never mix
    places = clean_days.copy()
    dice.shuffle(places)

    plan = {}
    for kind in kinds:
        number_of_places = 0
        while number_of_places < mistakes_of_each_kind:
            person, day = places.pop()

            # late rows need next days to arrive
            if kind == "late" and add_days(day, 3) > last_practice_day:
                continue
            # this kind needs row with start and end
            if kind == "backwards" and len(read_rows(day, "phonelock", [person])) == 0:
                continue

            plan[(person, day)] = kind
            number_of_places = number_of_places + 1
    return plan


def choose_window(day, shortest_minutes, longest_minutes):
    length = dice.randint(shortest_minutes, longest_minutes) * one_minute
    start = find_midnight(day) + dice.randint(0, one_day - length)
    return start, start + length


def split_rows(rows, person, start, end):
    inside = []
    outside = []
    for row in rows:
        if row[0] == person and start <= row[1] < end:
            inside.append(row)
        else:
            outside.append(row)
    return inside, outside


# each function gives back all rows of day, rows with mistake, and remark for answers


def make_copy(rows, person, day):
    start, end = choose_window(day, 5, 60)
    inside, outside = split_rows(rows, person, start, end)
    return outside + inside + inside, inside, "rows came two times"


def make_hole(rows, person, day):
    start, end = choose_window(day, 60, 300)
    inside, outside = split_rows(rows, person, start, end)
    return outside, inside, "rows are gone"


def make_late(rows, person, day):
    start, end = choose_window(day, 60, 180)
    inside, outside = split_rows(rows, person, start, end)
    return outside, inside, f"rows belong to {day}"


def make_wrong_clock(rows, person, day):
    start, end = choose_window(day, 10, 60)
    inside, outside = split_rows(rows, person, start, end)
    wrong_clocks = {
        "clock started again in 1970": -start,
        "clock is one month ahead": 30 * one_day,
        "clock is one year ahead": 365 * one_day,
    }
    remark = dice.choice(list(wrong_clocks))
    wrong_rows = []
    for person_number, time, activity in inside:
        wrong_rows.append([person_number, time + wrong_clocks[remark], activity])
    return outside + wrong_rows, wrong_rows, remark


def make_impossible_value(rows, person, day):
    start, end = choose_window(day, 5, 30)
    inside, outside = split_rows(rows, person, start, end)
    # real values are only 0, 1, 2 and 3
    impossible_value = dice.choice([-1, 4, 7, 99])
    wrong_rows = []
    for person_number, time, activity in inside:
        wrong_rows.append([person_number, time, impossible_value])
    return outside + wrong_rows, wrong_rows, f"activity is {impossible_value}"


def make_unknown_person(rows, person, day):
    start, end = choose_window(day, 10, 60)
    inside, outside = split_rows(rows, person, start, end)
    # study has no person with these numbers
    unknown_person = dice.choice(["6", "11", "60", "88"])
    wrong_rows = []
    for person_number, time, activity in inside:
        wrong_rows.append([unknown_person, time, activity])
    return outside + wrong_rows, wrong_rows, f"rows belong to person {person}"


def make_second_app(rows, person, day):
    # app runs two times, second one writes same thing one second later
    start, end = choose_window(day, 60, 180)
    inside, outside = split_rows(rows, person, start, end)
    extra_rows = []
    for person_number, time, activity in inside:
        extra_rows.append([person_number, time + 1, activity])
    return outside + inside + extra_rows, extra_rows, "app ran two times"


def make_backwards(rows, person, day):
    rows_of_person = []
    for row in rows:
        if row[0] == person:
            rows_of_person.append(row)
    old_row = dice.choice(rows_of_person)
    new_row = [person, old_row[2], old_row[1]]
    rows[rows.index(old_row)] = new_row
    return rows, [new_row], "end is before start"


make_mistake = {
    "copy": make_copy,
    "hole": make_hole,
    "late": make_late,
    "wrong_clock": make_wrong_clock,
    "impossible_value": make_impossible_value,
    "unknown_person": make_unknown_person,
    "second_app": make_second_app,
    "backwards": make_backwards,
}


if __name__ == "__main__":
    clean_days = read_clean_days()
    plan = choose_places(clean_days)

    answers = []
    late_rows = {}
    rows_before = 0
    rows_after = 0

    for day in sorted({day for person, day in clean_days}):
        people = [person for person, clean_day in clean_days if clean_day == day]

        rows_of_sensors = {}
        for sensor_name in sensor_names:
            rows_of_sensors[sensor_name] = read_rows(day, sensor_name, people)
            rows_before = rows_before + len(rows_of_sensors[sensor_name])

        for person in people:
            if (person, day) not in plan:
                continue

            kind = plan[(person, day)]
            sensor_name = "activity"
            if kind == "backwards":
                sensor_name = "phonelock"

            new_rows, wrong_rows, remark = make_mistake[kind](rows_of_sensors[sensor_name], person, day)
            rows_of_sensors[sensor_name] = new_rows

            file_day = day
            if kind == "late":
                file_day = add_days(day, dice.randint(1, 3))
                late_rows[file_day] = late_rows.get(file_day, []) + wrong_rows

            times = [row[1] for row in wrong_rows]
            person_in_file = wrong_rows[0][0]
            answers.append(
                [kind, sensor_name, person_in_file, file_day, min(times), max(times), len(wrong_rows), remark]
            )

        rows_of_sensors["activity"] = rows_of_sensors["activity"] + late_rows.get(day, [])

        for sensor_name in sensor_names:
            write_rows(day, sensor_name, rows_of_sensors[sensor_name])
            rows_after = rows_after + len(rows_of_sensors[sensor_name])

    Path("answers").mkdir(exist_ok=True)
    with open("answers/practice.csv", "w", newline="") as answers_file:
        writer = csv.writer(answers_file)
        writer.writerow(
            ["mistake", "kind", "sensor", "person", "file_day", "first_time", "last_time", "number_of_rows", "remark"]
        )
        for number, answer in enumerate(answers, start=1):
            writer.writerow([number] + answer)

    print("kind              mistakes     rows")
    rows_of_kinds = {}
    for kind in kinds:
        answers_of_kind = [answer for answer in answers if answer[0] == kind]
        rows_of_kinds[kind] = sum(answer[6] for answer in answers_of_kind)
        print(f"{kind:18} {len(answers_of_kind):7}  {rows_of_kinds[kind]:7,}")

    rows_added = rows_of_kinds["copy"] + rows_of_kinds["second_app"]
    rows_taken = rows_of_kinds["hole"]

    print()
    print("clean days:         ", len(clean_days))
    print("hidden mistakes:    ", len(answers))
    print("rows before:        ", f"{rows_before:,}")
    print("rows added:         ", f"{rows_added:,}")
    print("rows taken out:     ", f"{rows_taken:,}")
    print("rows after:         ", f"{rows_after:,}")
    if rows_after == rows_before + rows_added - rows_taken:
        print("numbers fit together")
    else:
        print("problem: numbers do not fit together")
