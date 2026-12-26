import sys

from database import open_database

# words after report_day.py say which day and which data
day = sys.argv[1]
data_name = sys.argv[2]

with open_database(data_name) as database:
    problems = database.execute(
        """
        select coalesce(problem, 'good') as name, count(*)
        from checked.activity_checked
        where file_day = %s
        group by name
        order by count(*) desc
        """,
        [day],
    ).fetchall()
    holes = database.execute(
        "select person, minutes from checked.holes where real_day = %s order by minutes desc", [day]
    ).fetchall()

print("rows that came on", day)
for name, number_of_rows in problems:
    print(f"  {name:18} {number_of_rows:>9,}")

print("holes on this day:", len(holes))
for person, minutes in holes:
    print("  person", person, "was silent for", minutes, "minutes")
