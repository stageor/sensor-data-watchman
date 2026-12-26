import json
from pathlib import Path

from database import open_database

# page shows only how many rows came in each hour, never what person was doing
with open_database("real") as database:
    hours = database.execute(
        """
        select
            person,
            real_day::text,
            extract(hour from to_timestamp(time) at time zone 'America/New_York')::integer as hour,
            count(*) filter (where problem is null or problem = 'late') as kept,
            count(*) filter (where problem != 'late') as stopped
        from checked.activity_checked
        group by person, real_day, hour
        order by person, real_day, hour
        """
    ).fetchall()
    missing_minutes = database.execute(
        "select person, day::text, missing_minutes::integer from checked.day_report"
    ).fetchall()

people = sorted({person for person, day, hour, kept, stopped in hours})
days = sorted({day for person, day, hour, kept, stopped in hours})

# phones[person][day] = missing minutes, kept rows of 24 hours, stopped rows of 24 hours
phones = {}
for person, day, minutes in missing_minutes:
    phones.setdefault(person, {})[day] = [minutes, [0] * 24, [0] * 24]
for person, day, hour, kept, stopped in hours:
    phones[person][day][1][hour] = kept
    phones[person][day][2][hour] = stopped

# exam result comes from file that score.py wrote
exam = []
for line in Path("answers/exam_result.txt").read_text().splitlines():
    words = line.split()
    if len(words) == 6 and words[2] == "of":
        exam.append([words[0], int(words[1]), int(words[3])])

page_data = {"people": people, "days": days, "phones": phones, "exam": exam}
Path("docs").mkdir(exist_ok=True)
Path("docs/data.js").write_text("const watchman = " + json.dumps(page_data, separators=(",", ":")) + ";\n")

print("people:", len(people), " days:", len(days), " exam kinds:", len(exam))
print("size of docs/data.js:", round(Path("docs/data.js").stat().st_size / 1000), "kB")
