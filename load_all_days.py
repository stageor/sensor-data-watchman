import sys
import time

from database import make_database, open_database
from load_day import days_folders, load_day, sensor_names

# word after load_all_days.py says which data to load
data_name = "real"
if len(sys.argv) > 1:
    data_name = sys.argv[1]

make_database(data_name)

start_moment = time.time()
rows_in_all_files = 0

day_folders = sorted(days_folders[data_name].glob("2013-*"))
for day_folder in day_folders:
    results = load_day(day_folder.name, data_name)

    rows_of_day = 0
    for rows_in_file, rows_in_database in results.values():
        rows_of_day = rows_of_day + rows_in_file

    remark = ""
    for sensor_name in sensor_names:
        if sensor_name not in results:
            remark = remark + " no " + sensor_name + " file came"

    print(f"{day_folder.name}  {rows_of_day:>9,} rows{remark}")
    rows_in_all_files = rows_in_all_files + rows_of_day

# count again in finished database, this is second check
rows_in_whole_database = 0
print()
with open_database(data_name) as database:
    for sensor_name in sensor_names:
        number_of_rows = database.execute(f"select count(*) from raw.{sensor_name}").fetchone()[0]
        print(f"{sensor_name:12} {number_of_rows:>12,}")
        rows_in_whole_database = rows_in_whole_database + number_of_rows

seconds = round(time.time() - start_moment)
print()
print("days:            ", len(day_folders))
print("rows in files:   ", f"{rows_in_all_files:,}")
print("rows in database:", f"{rows_in_whole_database:,}")
print("time:            ", seconds, "seconds")
