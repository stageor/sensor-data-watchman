import csv
from pathlib import Path

from database import open_database

with open_database() as database:
    number_of_all_days = database.execute(
        "select count(*) from (select distinct person, file_day from raw.activity) as days"
    ).fetchone()[0]
    clean_days = database.execute(Path("clean_days.sql").read_text()).fetchall()

with open("data/clean_days.csv", "w", newline="") as clean_days_file:
    writer = csv.writer(clean_days_file)
    writer.writerow(["person", "day", "number_of_rows"])
    writer.writerows(clean_days)

people = set()
for person, day, number_of_rows in clean_days:
    people.add(person)

print("days of all people:", f"{number_of_all_days:,}")
print("clean days:        ", f"{len(clean_days):,}")
print("people:            ", len(people))
