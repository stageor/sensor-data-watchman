import csv
import sys
from pathlib import Path

from database import make_database, open_database

sensor_names = ["activity", "phonelock", "phonecharge", "dark"]

days_folders = {
    "real": Path("data/days"),
    "practice": Path("data/practice/days"),
    "exam": Path("data/exam/days"),
    "test": Path("data/test/days"),
}


def load_sensor(database, sensor_name, day_file, day):
    # old rows of this day go out first, so loading same day again makes no copies
    database.execute(f"delete from raw.{sensor_name} where file_day = %s", [day])

    rows_in_file = 0
    with open(day_file) as opened_file:
        lines = csv.reader(opened_file)
        column_names = next(lines)

        # copy is fast way to put many rows in database
        with database.cursor().copy(f"copy raw.{sensor_name} from stdin") as copy:
            for line in lines:
                copy.write_row(line + [day])
                rows_in_file = rows_in_file + 1

    question = f"select count(*) from raw.{sensor_name} where file_day = %s"
    rows_in_database = database.execute(question, [day]).fetchone()[0]
    if rows_in_file != rows_in_database:
        raise ValueError(f"{sensor_name} has other number of rows in database, nothing is saved")

    return rows_in_file, rows_in_database


def load_day(day, data_name="real"):
    day_folder = days_folders[data_name] / day
    if not day_folder.exists():
        print("no folder for day", day)
        sys.exit(1)

    results = {}

    # if something goes wrong in middle, nothing is saved
    with open_database(data_name) as database:
        database.execute(Path("tables.sql").read_text())
        for sensor_name in sensor_names:
            day_file = day_folder / f"{sensor_name}.csv"
            if day_file.exists():
                results[sensor_name] = load_sensor(database, sensor_name, day_file, day)

    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("write day too, like this: python load_day.py 2013-04-04")
        sys.exit(1)

    day = sys.argv[1]
    data_name = "real"
    if len(sys.argv) > 2:
        data_name = sys.argv[2]

    make_database(data_name)
    results = load_day(day, data_name)

    print("day", day)
    for sensor_name in sensor_names:
        if sensor_name in results:
            rows_in_file, rows_in_database = results[sensor_name]
            print(f"  {sensor_name:12} file {rows_in_file:>9,}   database {rows_in_database:>9,}")
        else:
            print(f"  {sensor_name:12} no file came")
    print("  saved")
