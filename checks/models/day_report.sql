-- one line for each person and day
-- here people see fast which days they can use

with clean_rows as (
    select
        person,
        day,
        count(*) as clean_rows,
        count(*) filter (where came_late) as late_rows
    from {{ ref('activity_clean') }}
    group by person, day
),

missing_time as (
    select
        person,
        real_day as day,
        count(*) as holes,
        sum(minutes) as missing_minutes
    from {{ ref('holes') }}
    group by person, real_day
)

select
    clean_rows.person,
    clean_rows.day,
    clean_rows.clean_rows,
    clean_rows.late_rows,
    coalesce(missing_time.holes, 0) as holes,
    coalesce(missing_time.missing_minutes, 0) as missing_minutes,
    missing_time.holes is null as day_is_complete
from clean_rows
left join missing_time
    on missing_time.person = clean_rows.person
    and missing_time.day = clean_rows.day
