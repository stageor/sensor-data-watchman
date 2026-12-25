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
