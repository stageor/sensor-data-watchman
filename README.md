# Sensor Data Watchman

[![test](https://github.com/stageor/sensor-data-watchman/actions/workflows/test.yml/badge.svg)](https://github.com/stageor/sensor-data-watchman/actions/workflows/test.yml)

Phones that collect sensor data for a health study go silent, send the same rows twice, or write the wrong time. If nobody notices, a model learns from wrong data. This project loads the data day by day, checks it, and stops the bad rows before anybody uses them.

**[Look at it](https://stageor.github.io/sensor-data-watchman/)** | **[Result](#result)** | **[How it works](#how-it-works)** | **[What broke and how I fixed it](notes.md)**

<a href="https://stageor.github.io/sensor-data-watchman/"><img src="docs/picture.png" width="760" alt="Every square is one phone on one day. Dark squares have many missing hours. Person 45 was silent for two hours and then sent 4,765 rows in one hour"></a>

*Every small square is one phone on one day. The darker it is, the more hours are missing. On the page you can choose a square and see what the Watchman kept and what it stopped.*

## In short

| What | Result |
|---|---|
| **Final exam** | found 149 of 200 hidden mistakes, in data the checks had never seen |
| **Real data checked** | 22,842,191 rows from 49 phones |
| **Rows stopped, with the reason** | 1,824,831 |
| **One surprise** | one phone out of 49 is behind 79 of 100 rejected rows |

### Built with

| Tool | What it does here |
|---|---|
| Python | loads the files day by day |
| PostgreSQL | the database with clean and rejected rows |
| SQL | the checks |
| dbt | runs the checks in the right order and tests the tables |
| Airflow | starts everything for each new day |
| Docker | starts the database and Airflow |
| GitHub Actions | runs 11 tests on a fresh database after every push |

## The problem in plain words

In a health study, people carry a phone for weeks. The phone writes down many times each hour if the person is still, walking or running. Later, somebody uses this data to answer questions such as "do people who move more sleep better?"

But phones are not careful workers. The battery dies and hours are missing. The app sends the same rows again. The clock shows the wrong date. None of this gives an error. The table just looks a little fuller or a little emptier than it should, and the answer at the end is wrong.

One real example from this data: on 4 April 2013, the phone of person 45 was silent for two hours and then sent 4,765 rows in one hour. A normal hour has about 345. Somebody who only counts rows would think that this person had a very busy hour. In fact, 2,196 of these rows were exact copies.

The Watchman stands between the phones and the people who use the data. Every row must pass it first. A good row goes on. A bad row goes to its own table with the reason next to it, so a person can look at every decision.

## Result

The final exam has 200 hidden mistakes in new data that the checks had never seen: 508 days, from 44 people. It was saved on GitHub before the first run, and no check was changed after it. `answers/exam_result.txt` has the full output.

| Hidden mistake | Found |
|---|---|
| copy: the same rows came two times | 20 of 20 |
| hole: hours are missing | 19 of 20 |
| late: rows came up to 7 days later | 20 of 20 |
| wrong_clock: the date is wrong | 20 of 20 |
| impossible_value: the activity does not exist | 20 of 20 |
| unknown_person: nobody in the study has this number | 20 of 20 |
| second_app: the app ran two, three or four times | 10 of 20 |
| backwards: the end is before the start | 20 of 20 |
| clock_few_hours: the clock is wrong by 1 to 5 hours | 0 of 20 |
| stuck: the sensor says the same thing for hours | 0 of 20 |
| **Together** | **149 of 200** |

669 of 4,166,486 rows were good and got a mark anyway.

The last two kinds are new in the exam, and there is no check for them. On the practice data the score is 200 of 200, but I knew those mistakes while I wrote the checks. The exam is the honest number.

### What these numbers mean

- **149 of 200 is not a perfect score, and that is the point of the exam.** On the practice data the checks found everything, because I knew those mistakes. The exam shows what happens with mistakes that nobody thought of.
- **Most of the missed mistakes are of two new kinds.** A sensor that is stuck and a clock that is wrong by a few hours both make rows that look normal one by one. There was no check for them, so 40 of the 51 missed mistakes come from there.
- **Few good rows are stopped.** 669 of more than 4 million is about 2 in 10,000. A check that marks everything would find every mistake too, but nobody could use it.

## What it found in the real data

| | |
|---|---|
| Rows that came | 22,842,191 |
| Rows that people can use | 21,017,360 |
| Rejected: too many rows in a short time | 1,701,181 |
| Rejected: exact copies | 123,650 |
| Days of all people | 2,866 |
| Days with a hole longer than 30 minutes | 774 |

One phone out of 49 is behind 79 of 100 rejected rows. Other phones record for one minute and then rest for three. The phone of person 59 recorded almost without a rest. These rows are not wrong, but this one person would count about four times.

Nobody knows the right answers for the real data. How good the checks are, only the exam can say.

## How it works

Follow one day of data through the project.

- **Morning: the files come.** All rows of one day are in one folder. First the program asks if the files are really there. If not, it stops with an error, because a quiet empty day would be worse.
- **Loading.** The rows go into PostgreSQL in one step. If something goes wrong in the middle, nothing is saved. If the same day is loaded again, the old rows of this day go out first, so there are never two copies.
- **Checking.** dbt runs the checks written in SQL. Every row gets one more column with its problem, and it stays empty when the row is good. Holes are searched for separately, by looking at the time between two rows.
- **Sorting.** Good rows go to the clean table. Bad rows go to the rejected table, with the reason. A test counts that clean and rejected rows together are exactly the rows that came.
- **Report.** At the end there is a short report for the day. Airflow starts all of this by itself for each new day.

```mermaid
flowchart LR
    A[Files of one day] --> B[load_day.py]
    B --> C[(PostgreSQL)]
    C --> D[Checks in dbt]
    D --> E[Clean rows]
    D --> F[Rejected rows, with the reason]
    D --> G[Holes, where rows are missing]
```

<details>
<summary><b>All steps, one by one</b></summary>

1. `get_data.py` checks that the download is complete and takes out the four sensors.
2. `make_day_files.py` makes one folder for each day, because real data also comes day by day.
3. `load_day.py` puts one day into PostgreSQL. Running it again does not make copies, and if something goes wrong, nothing is saved.
4. `load_all_days.py` does this for all 67 days and counts the rows again at the end.
5. `hide_mistakes.py` takes 630 clean days and hides 200 mistakes in them. The answers are in `answers/practice.csv`. `hide_exam.py` does the same for the final exam.
6. The folder `checks` is a dbt project. It gives every row a column `problem`, which is empty when the row is good. Holes have their own table, because a missing row can not get a mark.
7. At the end there are two tables: clean rows, and rejected rows with the reason. Nothing is deleted. `day_report` says for each person and day if the day is complete.
8. dbt runs 9 tests on these tables, for example that every row that came is either clean or rejected.
9. `score.py` compares the found mistakes with the answers.
10. Airflow does all of this day by day. Each run asks if the files came, loads them, runs the checks, and writes a short report. When no files come, the run is red and nothing is loaded.
11. After every push, GitHub starts a fresh database, makes a small day of phone data with one mistake for each person, and runs 11 tests.

</details>

### What each check looks at

| Check | How it decides |
|---|---|
| Unknown person | the number is not in the list of people in the study |
| Impossible value | the activity is not one of the four values that exist |
| Wrong clock | the date is later than the file, or more than 7 days earlier |
| Copy | same person, same second and same activity came before |
| Too many rows | a phone normally writes about 23 rows in 4 minutes. With 46, only every second row stays |
| Late | the row is good but came some days later. It stays in the clean table with a mark |
| Hole | more than 30 minutes between two rows |

The limits come from looking at the real data first. For example, the normal phone writes for one minute and rests for three, and this is why the check counts in blocks of 4 minutes.

### Why it is built this way

| Choice | Reason |
|---|---|
| One day at a time | Real data also comes day by day |
| Loading a day again makes no copies | A run that stopped in the middle can simply start again |
| Bad rows are kept in their own table | Nothing is deleted, so a person can look at every decision |
| Holes have their own table | A missing row can not get a mark |
| No files, red run | A day that is missing quietly is worse than an error |

## Where this could be used

The checks here are for phones, but the problems are the same wherever a machine sends data by itself:

- **Health studies.** This is the case of the project. A model for sleep or stress is only as good as the rows it learns from.
- **Machines in a factory.** A sensor that is silent or repeats itself looks the same as a silent phone.
- **Electricity meters, buses and weather stations.** They also send rows with a time, and a wrong clock or a double message can change a daily total.

What would change is the list of values that are allowed and the normal number of rows. The way of working can stay the same.

## What I learned

- **Look at the data first, build the checks after that.** I found the first copies and holes by opening one single day of one person.
- **Broken data can not be used as a test.** If a check finds something, nobody knows if it is my hidden mistake or an old one. So I hid mistakes only in days that were clean before.
- **A green test can also mean that the test does nothing.** I broke the tables on purpose in six ways, and each time at least one dbt test turned red. After that I trusted them.
- **A missing thing is harder to find than a wrong thing.** Every check puts a mark on a row, but in a hole there is no row. It needed its own table.
- **"Too many" is not the same as "wrong".** The rows of person 59 are real. But without the Watchman, this one person would count about four times in every average, and nobody would see why.

The full story is in [notes.md](notes.md).

## What it can not do

- **Stuck sensor.** If the sensor says "running" for five hours, every row looks normal. These rows go into the clean table.
- **Clock wrong by a few hours.** The Watchman saw a hole in all 20 cases, because the rows are missing at the right time. But it does not say that the clock is the reason.
- **Right name for a second app.** In 9 of the 10 cases that count as missed, enough extra rows were stopped, but part of them got the name "copy". When two apps write the same thing in the same second, the rows look exactly the same.
- **Holes over midnight.** The check looks at each day alone. One hole had 26 minutes before midnight, which is under the limit of 30, so this part was not seen.

## What I would build next

- A check for a stuck sensor. It must know how long a person can really do the same thing.
- A check that looks at two days together, so a hole over midnight is seen as one hole.
- Checks that work only on new rows. Now all tables are made new every day, and this gets slower with each day.
- After these changes, a new exam. The old one can not be used again, because I know its answers now.

## The data

The data is real. In the StudentLife study, students of Dartmouth College carried a phone for 10 weeks in 2013. This project uses four of the sensors:

| Sensor | What it says | Rows |
|---|---|---|
| activity | is the person still, walking or running | 22,842,191 |
| phonelock | when the phone was locked | 9,275 |
| phonecharge | when the phone was charging | 3,318 |
| dark | when the phone was in a dark place | 7,269 |

Location and health answers are not used. The data itself is not in this repository, only the code that reads it.

It already has real problems inside. On 4 April 2013, the phone of person 45 sent nothing for two hours and then 4,765 rows in one hour. A normal hour has about 345.

## Run it

You need [Docker](https://www.docker.com/products/docker-desktop/) and Python 3.14.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
curl -L --fail --create-dirs -o data/dataset_rds.zip "https://zenodo.org/records/3529253/files/dataset_rds.zip?download=1"
docker compose up -d --wait database
python get_data.py
python make_day_files.py
python load_all_days.py
python find_clean_days.py
python hide_mistakes.py
python load_all_days.py practice
cd checks && dbt build && cd ..
python show_result.py
python score.py
```

<details>
<summary><b>Run the final exam, the real data, the tests and Airflow</b></summary>

For the final exam:

```
python hide_exam.py
python load_all_days.py exam
cd checks && dbt build --target exam && cd ..
python score.py exam
```

For the real data and the live page:

```
cd checks && dbt build --target real && cd ..
python show_result.py real
python make_page.py
```

To run the tests:

```
pytest -v
```

To let Airflow do the practice days by itself, start with an empty practice database:

```
docker compose exec -T database dropdb -U watchman --if-exists practice
docker compose up -d --build --wait
```

Then open [localhost:8080/dags/watchman](http://localhost:8080/dags/watchman). The 32 days need about 10 minutes. The last one is red on purpose, because no files come on 27 April.

If `pip install` stops with "certificate verify failed" on a Mac, run these two lines and try again:

```
pip install certifi
export SSL_CERT_FILE="$(python -m certifi)"
```

The download is 230 MB. The day files and the databases need about 6 GB more.

</details>

## Where the data is from

- Data file: "studentlife data in RData format", [zenodo.org/records/3529253](https://zenodo.org/records/3529253), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I took out four sensors, gave the columns new names and cut the rows into days.
- Study: Wang et al., "StudentLife: Assessing Mental Health, Academic Performance and Behavioral Trends of College Students using Smartphones", UbiComp 2014, [studentlife.cs.dartmouth.edu](https://studentlife.cs.dartmouth.edu/)
