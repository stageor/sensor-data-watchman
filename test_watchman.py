import csv
import subprocess
import sys
from pathlib import Path

import pytest

from database import make_database, open_database
from hide_mistakes import find_midnight, one_day, split_rows
from load_day import days_folders, load_day

# real phone data is not on github, so tests make their own small data
# two days, eight people, and each person has one mistake
first_day = "2013-04-01"
second_day = "2013-04-02"
broken_day = "2013-04-03"
one_hour = 60 * 60
rows_in_one_hour = 15 * 23


def make_normal_day(person, day):
    # phone writes 23 rows in one minute, then rests three minutes
    midnight = find_midnight(day)
    rows = []
    for recording in range(360):
        for number in range(23):
            time = midnight + recording * 240 + number * 5 // 2
            rows.append([person, time, 0])
    return rows


def take_hour(rows, person, hour):
    start = find_midnight(first_day) + hour * one_hour
    return split_rows(rows, person, start, start + one_hour)


def write_file(day, sensor_name, rows):
    day_folder = days_folders["test"] / day
    day_folder.mkdir(parents=True, exist_ok=True)
    with open(day_folder / f"{sensor_name}.csv", "w", newline="") as opened_file:
        writer = csv.writer(opened_file)
        writer.writerow(["person", "first", "second"])
        writer.writerows(rows)


def make_test_data():
    # person 1 has no mistake
    rows = make_normal_day(1, first_day)

    # person 2: one hour came two times
    normal = make_normal_day(2, first_day)
    hour, rest = take_hour(normal, 2, 10)
    rows = rows + rest + hour + hour

    # person 3: one hour is missing
    normal = make_normal_day(3, first_day)
    hour, rest = take_hour(normal, 3, 12)
    rows = rows + rest

    # person 4: clock is one year ahead for one hour
    normal = make_normal_day(4, first_day)
    hour, rest = take_hour(normal, 4, 8)
    rows = rows + rest
    for person, time, activity in hour:
        rows.append([person, time + 365 * one_day, activity])

    # person 5: activity 99 does not exist
    normal = make_normal_day(5, first_day)
    hour, rest = take_hour(normal, 5, 8)
    rows = rows + rest
    for person, time, activity in hour:
        rows.append([person, time, 99])

    # person 7: app runs two times, second one is one second later
    normal = make_normal_day(7, first_day)
    hour, rest = take_hour(normal, 7, 15)
    rows = rows + rest + hour
    for person, time, activity in hour:
        rows.append([person, time + 1, activity])

    # person 8: one hour comes one day later
    normal = make_normal_day(8, first_day)
    late_hour, rest = take_hour(normal, 8, 20)
    rows = rows + rest

    # person 99 is not in study
    rows = rows + make_normal_day(99, first_day)

    write_file(first_day, "activity", rows)
    write_file(second_day, "activity", make_normal_day(8, second_day) + late_hour)

    # phone of person 2 was unlocked before it was locked
    midnight = find_midnight(first_day)
    write_file(first_day, "phonelock", [[1, midnight, midnight + 4000], [2, midnight + 4000, midnight]])
    for day, sensor_name in [
        (first_day, "phonecharge"),
        (first_day, "dark"),
        (second_day, "phonelock"),
        (second_day, "phonecharge"),
        (second_day, "dark"),
    ]:
        write_file(day, sensor_name, [])


@pytest.fixture(scope="session")
def database():
    # this runs one time, before all tests
    make_test_data()
    make_database("test")
    load_day(first_day, "test")
    load_day(second_day, "test")

    dbt = Path(sys.executable).parent / "dbt"
    subprocess.run([dbt, "build", "--target", "test"], cwd="checks", check=True)

    with open_database("test") as opened_database:
        yield opened_database


def count_problem(database, person, problem):
    question = "select count(*) from checked.activity_checked where person = %s and problem = %s"
    return database.execute(question, [person, problem]).fetchone()[0]


def count_all_problems(database, person):
    question = "select count(*) from checked.activity_checked where person = %s and problem is not null"
    return database.execute(question, [person]).fetchone()[0]


def test_good_person_gets_no_mark(database):
    assert count_all_problems(database, 1) == 0


def test_copy_is_found(database):
    assert count_problem(database, 2, "copy") == rows_in_one_hour
    assert count_all_problems(database, 2) == rows_in_one_hour


def test_hole_is_found(database):
    holes = database.execute("select minutes from checked.holes where person = 3").fetchall()
    assert len(holes) == 1
    assert 60 <= holes[0][0] <= 64


def test_wrong_clock_is_found(database):
    assert count_problem(database, 4, "wrong_clock") == rows_in_one_hour


def test_impossible_value_is_found(database):
    assert count_problem(database, 5, "impossible_value") == rows_in_one_hour


def test_only_half_of_two_apps_stays(database):
    assert count_problem(database, 7, "too_many_rows") == rows_in_one_hour
    assert count_all_problems(database, 7) == rows_in_one_hour


def test_late_rows_stay_and_close_hole(database):
    late_rows = database.execute(
        "select count(*) from checked.activity_clean where person = 8 and came_late"
    ).fetchone()[0]
    holes = database.execute("select count(*) from checked.holes where person = 8").fetchone()[0]
    assert late_rows == rows_in_one_hour
    assert holes == 0


def test_unknown_person_is_not_in_clean_rows(database):
    rows = database.execute("select count(*) from checked.activity_clean where person = 99").fetchone()[0]
    assert rows == 0
    assert count_problem(database, 99, "unknown_person") == 360 * 23


def test_backwards_is_found(database):
    rows = database.execute("select person, problem from checked.phone_times_rejected").fetchall()
    assert rows == [(2, "backwards")]


def test_loading_two_times_makes_no_copies(database):
    question = "select count(*) from raw.activity"
    rows_before = database.execute(question).fetchone()[0]
    database.commit()
    load_day(first_day, "test")
    rows_after = database.execute(question).fetchone()[0]
    assert rows_after == rows_before


def test_broken_file_saves_nothing(database):
    rows = make_normal_day(1, broken_day)
    rows.append([1, "this is not number", 0])
    write_file(broken_day, "activity", rows)
    with pytest.raises(Exception):
        load_day(broken_day, "test")

    question = "select count(*) from raw.activity where file_day = %s"
    assert database.execute(question, [broken_day]).fetchone()[0] == 0
