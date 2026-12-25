import warnings
from pathlib import Path

import pandas
import rdata

warnings.filterwarnings("ignore")

days_folder = Path("data") / "days"

# new column names for each sensor, order in file is same as here
sensor_columns = {
    "activity": {"uid": "person", "timestamp": "time", "activity_inference": "activity"},
    "phonelock": {"uid": "person", "start_timestamp": "start_time", "end_timestamp": "end_time"},
    "phonecharge": {"uid": "person", "start_timestamp": "start_time", "end_timestamp": "end_time"},
    "dark": {"uid": "person", "start_timestamp": "start_time", "end_timestamp": "end_time"},
}


def read_sensor(sensor_name):
    new_names = sensor_columns[sensor_name]
    table = rdata.read_rds(f"data/{sensor_name}.rds")
    table = table.rename(columns=new_names)
    table = table[list(new_names.values())]
    for column in table.columns:
        table[column] = table[column].astype("int64")
    return table


def find_day(table):
    time_column = "time"
    if "start_time" in table.columns:
        time_column = "start_time"

    # phones were in new hampshire, so new day starts at midnight in new york
    moments = pandas.to_datetime(table[time_column], unit="s", utc=True)
    return moments.dt.tz_convert("America/New_York").dt.floor("D")


def write_day_files(sensor_name, table):
    for day, rows_of_day in table.groupby(find_day(table)):
        day_folder = days_folder / day.strftime("%Y-%m-%d")
        day_folder.mkdir(parents=True, exist_ok=True)
        rows_of_day.to_csv(day_folder / f"{sensor_name}.csv", index=False)


def count_written_rows(sensor_name):
    number_of_files = 0
    number_of_rows = 0
    for day_file in days_folder.glob(f"*/{sensor_name}.csv"):
        number_of_files = number_of_files + 1
        with open(day_file) as opened_file:
            # first line has only column names
            number_of_rows = number_of_rows + sum(1 for line in opened_file) - 1
    return number_of_files, number_of_rows


if __name__ == "__main__":
    for sensor_name in sensor_columns:
        table = read_sensor(sensor_name)
        write_day_files(sensor_name, table)
        number_of_files, number_of_rows = count_written_rows(sensor_name)

        print()
        print(sensor_name)
        print("  rows before:", f"{len(table):,}")
        print("  rows after: ", f"{number_of_rows:,}")
        print("  day files:  ", number_of_files)
        if number_of_rows == len(table):
            print("  nothing is lost")
        else:
            print("  problem: number of rows is not same")

    print()
    print("days ready:", len(list(days_folder.glob("2013-*"))))
