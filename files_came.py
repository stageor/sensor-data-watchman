import sys

from load_day import days_folders, sensor_names

# words after files_came.py say which day and which data
day = sys.argv[1]
data_name = sys.argv[2]

missing_files = []
for sensor_name in sensor_names:
    day_file = days_folders[data_name] / day / f"{sensor_name}.csv"
    if day_file.exists():
        print("came:   ", day_file)
    else:
        print("missing:", day_file)
        missing_files.append(sensor_name)

# exit with 1 tells airflow that this task failed
if len(missing_files) > 0:
    print("no data for", day, "so nothing is loaded")
    sys.exit(1)
