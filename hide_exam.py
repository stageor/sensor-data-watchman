import csv
import random
from pathlib import Path

from hide_mistakes import add_days, find_midnight, one_day, one_minute, read_rows, sensor_names, split_rows

# exam uses only days after practice, checks have never seen them
first_exam_day = "2013-04-27"

# first 8 kinds are known from practice, but details are new
# last 2 kinds are new, there is no check for them
kinds = [
    "copy",
    "hole",
    "late",
    "wrong_clock",
    "impossible_value",
    "unknown_person",
    "second_app",
    "backwards",
    "clock_few_hours",
    "stuck",
]
mistakes_of_each_kind = 20
one_hour = 60 * one_minute

dice = random.Random(11)


def read_clean_days():
    clean_days = []
    with open("data/clean_days.csv") as clean_days_file:
        for line in csv.DictReader(clean_days_file):
            if line["day"] >= first_exam_day:
                clean_days.append((line["person"], line["day"]))
    return clean_days


def choose_places(clean_days):
    # each mistake gets its own person and day, so two mistakes never mix
    places = clean_days.copy()
    dice.shuffle(places)
    last_exam_day = max(day for person, day in clean_days)

    plan = {}
    used_places = set()
    for kind in kinds:
        number_of_places = 0
        while number_of_places < mistakes_of_each_kind:
            person, day = places.pop()
            if (person, day) in used_places:
                continue

            detail = ""
            if kind == "copy" and number_of_places % 2 == 1:
                detail = "other day"
            if kind == "hole" and number_of_places % 2 == 1:
                detail = "over midnight"

            # these rows need next days to arrive
            if (kind == "late" or detail == "other day") and add_days(day, 7) > last_exam_day:
                continue
            # hole over midnight needs next day of same person too
            next_place = (person, add_days(day, 1))
            if detail == "over midnight":
                if next_place not in clean_days or next_place in used_places:
                    continue
                used_places.add(next_place)
            # this kind needs row with start and end
            if kind == "backwards" and len(read_rows(day, "dark", [person])) == 0:
                continue

            used_places.add((person, day))
            plan[(person, day)] = (kind, detail)
            number_of_places = number_of_places + 1
    return plan


def choose_window(day, shortest_minutes, longest_minutes):
    length = dice.randint(shortest_minutes, longest_minutes) * one_minute
    start = find_midnight(day) + dice.randint(0, one_day - length)
    return start, start + length


def change_rows(rows, new_person=None, new_activity=None, more_seconds=0):
    new_rows = []
    for person, time, activity in rows:
        if new_person is not None:
            person = new_person
        if new_activity is not None:
            activity = new_activity
        new_rows.append([person, time + more_seconds, activity])
    return new_rows


def make_mistake(kind, rows, person, day):
    # gives back: all rows of day, rows with mistake, remark
    if kind == "copy":
        start, end = choose_window(day, 5, 60)
        inside, outside = split_rows(rows, person, start, end)
        return outside + inside + inside, inside, "rows came two times on same day"

    if kind == "hole":
        start, end = choose_window(day, 40, 300)
        inside, outside = split_rows(rows, person, start, end)
        return outside, inside, "rows are gone"

    if kind == "late":
        start, end = choose_window(day, 60, 180)
        inside, outside = split_rows(rows, person, start, end)
        return outside, inside, f"rows belong to {day}"

    if kind == "wrong_clock":
        start, end = choose_window(day, 10, 60)
        inside, outside = split_rows(rows, person, start, end)
        days_wrong = dice.choice([1, 10, -30, -4748])
        wrong_rows = change_rows(inside, more_seconds=days_wrong * one_day)
        return outside + wrong_rows, wrong_rows, f"clock is wrong by {days_wrong} days"

    if kind == "impossible_value":
        start, end = choose_window(day, 5, 30)
        inside, outside = split_rows(rows, person, start, end)
        value = dice.choice([5, -7, 42, 1000])
        wrong_rows = change_rows(inside, new_activity=value)
        return outside + wrong_rows, wrong_rows, f"activity is {value}"

    if kind == "unknown_person":
        start, end = choose_window(day, 10, 60)
        inside, outside = split_rows(rows, person, start, end)
        wrong_rows = change_rows(inside, new_person=dice.choice(["21", "26", "61", "100"]))
        return outside + wrong_rows, wrong_rows, f"rows belong to person {person}"

    if kind == "second_app":
        # in real data second app starts some seconds later, and sometimes there are four apps
        start, end = choose_window(day, 60, 180)
        inside, outside = split_rows(rows, person, start, end)
        more_apps = dice.choice([1, 1, 2, 3])
        extra_rows = []
        for app in range(more_apps):
            extra_rows = extra_rows + change_rows(inside, more_seconds=dice.randint(5, 100))
        return outside + inside + extra_rows, extra_rows, f"{more_apps} more apps were running"

    if kind == "clock_few_hours":
        # phone thinks it is in other country
        start, end = choose_window(day, 60, 240)
        inside, outside = split_rows(rows, person, start, end)
        hours_wrong = dice.choice([-5, -1, 1, 5])
        wrong_rows = change_rows(inside, more_seconds=hours_wrong * one_hour)
        return outside + wrong_rows, wrong_rows, f"clock is wrong by {hours_wrong} hours"

    if kind == "stuck":
        # sensor says same thing for hours
        start, end = choose_window(day, 180, 480)
        inside, outside = split_rows(rows, person, start, end)
        value = dice.choice([1, 2])
        wrong_rows = change_rows(inside, new_activity=value)
        return outside + wrong_rows, wrong_rows, f"sensor says {value} all the time"

    if kind == "backwards":
        rows_of_person = []
        for row in rows:
            if row[0] == person:
                rows_of_person.append(row)
        old_row = dice.choice(rows_of_person)
        new_row = [person, old_row[2], old_row[1]]
        rows[rows.index(old_row)] = new_row
        return rows, [new_row], "end is before start"


def write_rows(day, sensor_name, rows):
    column_names = ["person", "start_time", "end_time"]
    if sensor_name == "activity":
        column_names = ["person", "time", "activity"]

    day_folder = Path("data/exam/days") / day
    day_folder.mkdir(parents=True, exist_ok=True)
    with open(day_folder / f"{sensor_name}.csv", "w", newline="") as opened_file:
        writer = csv.writer(opened_file)
        writer.writerow(column_names)
        writer.writerows(rows)


if __name__ == "__main__":
    clean_days = read_clean_days()
    plan = choose_places(clean_days)

    answers = []
    # rows that arrive on later day
    later_rows = {}
    # holes that go on after midnight: next day -> person, end of hole, answer
    open_holes = {}
    rows_before = 0
    rows_after = 0

    for day in sorted({day for person, day in clean_days}):
        people = [person for person, clean_day in clean_days if clean_day == day]

        rows_of_sensors = {}
        for sensor_name in sensor_names:
            rows_of_sensors[sensor_name] = read_rows(day, sensor_name, people)
            rows_before = rows_before + len(rows_of_sensors[sensor_name])

        # second half of holes from yesterday
        for person, end, answer in open_holes.get(day, []):
            inside, outside = split_rows(rows_of_sensors["activity"], person, find_midnight(day), end)
            rows_of_sensors["activity"] = outside
            answer["last_time"] = inside[-1][1]
            answer["number_of_rows"] = answer["number_of_rows"] + len(inside)

        for person in people:
            if (person, day) not in plan:
                continue

            kind, detail = plan[(person, day)]
            sensor_name = "activity"
            if kind == "backwards":
                sensor_name = "dark"
            rows = rows_of_sensors[sensor_name]
            file_day = day

            if detail == "over midnight":
                midnight = find_midnight(add_days(day, 1))
                start = midnight - dice.randint(20, 150) * one_minute
                end = midnight + dice.randint(20, 150) * one_minute
                wrong_rows, new_rows = split_rows(rows, person, start, midnight)
                remark = "hole goes over midnight"
            else:
                new_rows, wrong_rows, remark = make_mistake(kind, rows, person, day)

            if detail == "other day":
                # one copy stays here, other copy comes some days later
                new_rows = new_rows[: len(new_rows) - len(wrong_rows)]
                file_day = add_days(day, dice.randint(1, 6))
                remark = f"same rows came already on {day}"
                later_rows[file_day] = later_rows.get(file_day, []) + wrong_rows
            if kind == "late":
                file_day = add_days(day, dice.randint(1, 7))
                later_rows[file_day] = later_rows.get(file_day, []) + wrong_rows

            rows_of_sensors[sensor_name] = new_rows
            times = [row[1] for row in wrong_rows]
            answer = {
                "kind": kind,
                "sensor": sensor_name,
                "person": wrong_rows[0][0],
                "file_day": file_day,
                "first_time": min(times),
                "last_time": max(times),
                "number_of_rows": len(wrong_rows),
                "remark": remark,
            }
            answers.append(answer)
            if detail == "over midnight":
                open_holes.setdefault(add_days(day, 1), []).append((person, end, answer))

        rows_of_sensors["activity"] = rows_of_sensors["activity"] + later_rows.get(day, [])
        for sensor_name in sensor_names:
            write_rows(day, sensor_name, rows_of_sensors[sensor_name])
            rows_after = rows_after + len(rows_of_sensors[sensor_name])

    with open("answers/exam.csv", "w", newline="") as answers_file:
        column_names = ["mistake"] + list(answers[0])
        writer = csv.DictWriter(answers_file, fieldnames=column_names)
        writer.writeheader()
        for number, answer in enumerate(answers, start=1):
            writer.writerow({"mistake": number} | answer)

    print("kind              mistakes     rows")
    rows_of_kinds = {}
    for kind in kinds:
        answers_of_kind = [answer for answer in answers if answer["kind"] == kind]
        rows_of_kinds[kind] = sum(answer["number_of_rows"] for answer in answers_of_kind)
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
