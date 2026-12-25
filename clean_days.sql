-- clean day means:
-- all 24 hours have data
-- each hour has between 250 and 360 rows, normal is about 345
-- phone never wrote two rows in same second

with hours as (
    select
        person,
        file_day,
        extract(hour from to_timestamp(time) at time zone 'America/New_York') as hour,
        count(*) as number_of_rows,
        count(distinct time) as number_of_seconds
    from raw.activity
    group by person, file_day, hour
)

select
    person,
    file_day,
    sum(number_of_rows) as number_of_rows
from hours
group by person, file_day
having count(*) = 24
    and min(number_of_rows) >= 250
    and max(number_of_rows) <= 360
    and sum(number_of_rows) = sum(number_of_seconds)
order by file_day, person
