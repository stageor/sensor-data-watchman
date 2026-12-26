import sys

from database import open_database

# word after show_result.py says which data to show
data_name = "practice"
if len(sys.argv) > 1:
    data_name = sys.argv[1]

with open_database(data_name) as database:
    rows_came = database.execute("select count(*) from raw.activity").fetchone()[0]
    clean_rows, late_rows = database.execute(
        "select sum(clean_rows), sum(late_rows) from checked.day_report"
    ).fetchone()
    reasons = database.execute(
        "select problem, count(*) from checked.activity_rejected group by problem order by count(*) desc"
    ).fetchall()
    number_of_days, complete_days, missing_minutes = database.execute(
        "select count(*), count(*) filter (where day_is_complete), sum(missing_minutes) from checked.day_report"
    ).fetchone()

print("activity rows that came:", f"{rows_came:>12,}")
print("clean rows:             ", f"{clean_rows:>12,}")
print("  of them came late:    ", f"{late_rows:>12,}")
print("rejected rows:          ", f"{rows_came - clean_rows:>12,}")
for problem, number_of_rows in reasons:
    print(f"  {problem:22}", f"{number_of_rows:>12,}")

print()
print("days of all people:     ", f"{number_of_days:>12,}")
print("complete days:          ", f"{complete_days:>12,}")
print("days with hole:         ", f"{number_of_days - complete_days:>12,}")
print("missing hours together: ", f"{round(missing_minutes / 60):>12,}")
