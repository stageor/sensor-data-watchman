import sys
import warnings

import pandas
import rdata

warnings.filterwarnings("ignore")

# phone records one minute, then rests three minutes
# so full normal hour has about 345 rows
most_rows_in_normal_hour = 400


def read_activity():
    table = rdata.read_rds("data/activity.rds")
    table = table.rename(columns={"uid": "person", "activity_inference": "activity"})
    table["time"] = pandas.to_datetime(table["timestamp"], unit="s", utc=True)
    table["time"] = table["time"].dt.tz_convert("America/New_York")
    return table


def show_day(table, person, day):
    rows_of_person = table[table["person"] == person]
    rows_of_day = rows_of_person[rows_of_person["time"].dt.strftime("%Y-%m-%d") == day]

    # true when same person, same second and same activity came before
    is_copy = rows_of_day.duplicated(["person", "timestamp", "activity"])
    hour_of_row = rows_of_day["time"].dt.hour

    print("person", person, "on", day)
    print()
    print("hour    rows  copies")
    for hour in range(24):
        number_of_rows = (hour_of_row == hour).sum()
        number_of_copies = is_copy[hour_of_row == hour].sum()
        bar = "█" * round(number_of_rows / 100)

        remark = ""
        if number_of_rows == 0:
            remark = "nothing came"
        if number_of_rows > most_rows_in_normal_hour:
            remark = "too many rows"

        print(f"{hour:02}:00  {number_of_rows:5}  {number_of_copies:5}  {bar} {remark}")


def count_full_days(table):
    table["hour"] = table["time"].dt.floor("h")
    hours_with_data = table[["person", "hour"]].drop_duplicates()
    hours_with_data["day"] = hours_with_data["hour"].dt.floor("D")
    hours_in_each_day = hours_with_data.groupby(["person", "day"], observed=True).size()

    number_of_days = len(hours_in_each_day)
    number_of_full_days = (hours_in_each_day == 24).sum()

    print()
    print("all", table["person"].nunique(), "people together")
    print("  days with data:         ", f"{number_of_days:,}")
    print("  days with all 24 hours: ", f"{number_of_full_days:,}")
    print("  days with missing hours:", f"{number_of_days - number_of_full_days:,}")


if __name__ == "__main__":
    person = "45"
    day = "2013-04-04"
    if len(sys.argv) == 3:
        person = sys.argv[1]
        day = sys.argv[2]

    activity_table = read_activity()
    show_day(activity_table, person, day)
    count_full_days(activity_table)
