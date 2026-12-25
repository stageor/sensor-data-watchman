import hashlib
import sys
import warnings
import zipfile
from pathlib import Path

import pandas
import rdata

data_folder = Path("data")
zip_file = data_folder / "dataset_rds.zip"
right_fingerprint = "353ae79f157097a57bff1c004634ba1b"

# only four sensors, no location and no health answers
sensor_names = ["activity", "phonelock", "phonecharge", "dark"]

# file was made with other language called R, reader warns about each R word
warnings.filterwarnings("ignore")


def check_download():
    if not zip_file.exists():
        print("zip file is not here, download it first")
        sys.exit(1)

    # same fingerprint means file came complete and nobody changed it
    fingerprint = hashlib.md5(zip_file.read_bytes()).hexdigest()
    if fingerprint != right_fingerprint:
        print("download is broken, delete zip file and download again")
        sys.exit(1)

    print("download is complete")


def take_sensor_file(sensor_name):
    with zipfile.ZipFile(zip_file) as opened_zip:
        for name_in_zip in opened_zip.namelist():
            if name_in_zip.lower().endswith("sensing/" + sensor_name + ".rds"):
                sensor_file = data_folder / (sensor_name + ".rds")
                sensor_file.write_bytes(opened_zip.read(name_in_zip))
                return sensor_file

        print("no file for", sensor_name, "in zip, these files are there:")
        for name_in_zip in opened_zip.namelist():
            print(name_in_zip)
        sys.exit(1)


def make_day(seconds):
    # phones were in new hampshire, so days are counted in new york time
    moment = pandas.Timestamp(seconds, unit="s", tz="America/New_York")
    return moment.strftime("%d %b %Y")


def show_sensor(sensor_name):
    sensor_file = take_sensor_file(sensor_name)
    table = rdata.read_rds(sensor_file)

    time_column = "timestamp"
    if "start_timestamp" in table.columns:
        time_column = "start_timestamp"

    number_of_rows = len(table)
    number_of_people = table["uid"].nunique()
    first_day = make_day(table[time_column].min())
    last_day = make_day(table[time_column].max())

    print()
    print(sensor_name)
    print("  rows:     ", f"{number_of_rows:,}")
    print("  people:   ", number_of_people)
    print("  first day:", first_day)
    print("  last day: ", last_day)
    print("  columns:  ", " | ".join(table.columns))


if __name__ == "__main__":
    check_download()
    for sensor_name in sensor_names:
        show_sensor(sensor_name)
    print()
    print("all four sensors are ready")
