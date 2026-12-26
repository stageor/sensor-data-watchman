# what broke and how i fixed it

## 1. am i allowed to use this data

- what i wanted: real phone data, because made up data is always too clean
- problem: page of StudentLife study has download, but it does not say which licence data has
- how i fixed it: same data is on zenodo too, and there licence is written, cc by 4.0. everybody can use it if they say where it is from
- i take only four sensors. location and health answers stay out, this project does not need them
- data is not in my github, only code that reads it

## 2. real data is already broken

- i opened one day, person 45 on 4 april 2013. normal hour has about 345 rows
- hole: from 13:00 to 15:00 nothing came
- too much: at 15:00 came 4,765 rows, 14 times more than normal. 2,196 of them are exact copies
- in all data 665 of 2,866 days have missing hours. part of them is just first or last day of person
- study says 48 students, file has 49 numbers. i do not know why, so i write it here
- lesson: look at data first, build checks after that

## 3. same day can come two times

- problem: if pipeline stops in middle and i start it again, same day is loaded again. then every row is there two times, and i made copies myself
- how i fixed it: before loading, old rows of that day go out. all in one go, so database is never half full
- i checked it: loaded 4 april two times, still 396,968 rows
- broken file saves nothing. i put word in place of number, load stopped and database had 0 rows of that day

## 4. i can not test with broken data

- plan was: hide 200 mistakes in data, then count how many my checks find
- problem: real data is already broken. if check finds something, i can not say if it is my mistake or old one
- how i fixed it: i hide mistakes only in clean days. clean means all 24 hours are there, each hour has 250 to 360 rows, and phone never wrote two rows in same second. 1,138 of 2,866 days are clean
- days until 26 april are for practice. days after that are for final exam, i do not touch them now
- answers/practice.csv says where each of 200 mistakes is

## 5. checks found 3 copies that i did not hide

- what i saw: i hid 4,863 copies, checks found 4,866
- why: when app runs two times, second one writes same thing one second later. sometimes phone already had same row in that second, then both rows look same
- so check was right and my count was too simple. score.py says now "rows with other name" for these 3 rows
- after first checks 150 of 200 mistakes are found. holes and second app are still missing

## 6. dbt did not install on my mac

- what broke: pip stopped with "certificate verify failed"
- why: one part of dbt downloads itself from github with python. python from python.org has no list of trusted certificates on mac, so it trusts nobody and stops
- how i fixed it: package certifi has this list. SSL_CERT_FILE shows python where list is
- i did not switch check off. python still checks that download really comes from github

## 7. app that runs two times

- problem: rows from second app come one second later, so they are not exact copies. check for copies found only 3 of 16,543 rows
- first i looked at real data. normal phone writes about 23 rows in 4 minutes. person 23 on 3 april has 46, person 45 sometimes has 93
- how i fixed it: count rows in every 4 minutes. when it is two times too many, keep only every second row. when it is four times, keep every fourth
- price: 29 good rows out of 5,132,524 got mark too, and 218 extra rows were not found. they are at start and end, where second app ran only part of 4 minutes
- when two apps write same thing, nobody can say which row is first one. i keep right number of rows, not right rows

## 8. hole is thing that is not there

- problem: every check puts mark on row. but in hole there is no row
- how i fixed it: holes have own table. it looks at time between two rows, and longer than 30 minutes is hole. midnight goes in too, or hole at end of day is never found
- surprise: 31 more holes than i hid. they are real. when phone writes wrong clock, its rows are missing in right place
- now 200 of 200 are found in practice. this is not proof, because i knew these mistakes when i wrote checks. final exam will show

## 9. who tests tests

- dbt has 9 tests for my tables. first run: all green. but green test can also mean that test does nothing
- so tables were broken on purpose: copies left in, late rows forgotten, unknown people left in, and so on, 6 times
- each time at least one test was red. now i trust them
- best one is no_row_is_lost: rows that came = clean rows + rejected rows. it was red 5 times out of 6
- rejected rows are not deleted. they have own table with reason, so somebody can look again
- late rows are not bad rows, they only came later. they stay in clean table with mark came_late

## 10. airflow does it alone

- until now i started everything by hand. airflow starts one run for each day: files_came, load_files, check_rows, report_day
- airflow and dbt want different versions of same packages. so dbt has its own python folder inside docker image
- test: practice database was empty, airflow filled it day by day. 31 days, then result was same as by hand: 5,099,204 clean rows and 33,320 rejected
- on 27 april no files come. this run is red, and that is right. airflow tries one more time, then stops before it loads anything. green run without data would be lie
- weak point: check_rows makes all tables new every day. so each day is slower, last day needs about 22 seconds. for years of data it must work only on new rows

## 11. final exam

- practice says 200 of 200, but i knew these mistakes. so i made exam: 200 new mistakes in 508 clean days after 26 april
- old kinds have new details: copy that comes days later, hole that goes over midnight, second app that starts some seconds later, up to four apps at same time
- two kinds are completely new, and i have no check for them: clock is wrong by few hours, and sensor that says same thing for hours
- rule: exam goes on github before first run. after that i change no check, so nobody can say that i fixed checks for exam
- numbers in checks, like 23 rows in 4 minutes, are from practice days

## 12. exam result: 149 of 200

- good: copy, late, wrong date, wrong value, unknown person and backwards are all found, also with new details
- stuck sensor: 0 of 20. each row looks normal alone. to find it, check must know how long person can really run
- clock wrong by few hours: 0 of 20. in all 20 cases hole was found, but check does not know why rows are missing
- second app: only 10 of 20 have right name. in 9 of other 10 enough rows were stopped, but part of them has name "copy". in practice second app was always one second later, so this was too easy and i did not see it
- hole over midnight: 1 of 10 missed. 26 minutes before midnight and 69 after. my check looks at each day alone, so 26 minutes looked fine
- i could fix this now, but i do not. checks that are changed after exam need new exam
- lesson: practice says 100 of 100, exam says 75 of 100. difference is mistakes that i did not think of

## 13. tests without real data

- problem: github should test code after every push, but phone data is not on github
- how i fixed it: tests make their own small day. eight people, each has one mistake, so i know right answer for each
- github starts empty database, loads this day, runs dbt and then 11 tests. nothing from my laptop is needed
- one test is only for person 1, who has no mistake. check that marks everything would find all mistakes too, but it would be useless

## 14. one phone out of 49

- now all real data: 22,842,191 rows came, 21,017,360 are clean, 1,824,831 are rejected. 774 of 2,866 days have hole
- surprise: person 59 has 79 of 100 rejected rows. other phones rest three minutes after each recording, this one did not
- are these rows wrong? no. but person 59 would count about four times in every average, and nobody would see why
- so watchman does not say "wrong", it says "too many rows". reason is next to row, and person decides
- here i have no answers file, so i can not say how many mistakes are missed. for this i need exam
