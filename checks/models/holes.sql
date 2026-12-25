-- hole means phone wrote nothing for long time
-- rows that are not there can not get mark, so holes have their own table

with times as (
    -- only time and person must be right here
    -- row with impossible value still shows that phone was working
    select person, real_day, time
    from {{ ref('activity_checked') }}
    where problem is null
        or problem not in ('unknown_person', 'wrong_clock')
),

days as (
    select distinct person, real_day
    from times
),

-- midnight goes in too, then hole at start or end of day is also found
times_with_midnights as (
    select person, real_day, time from times
    union all
    select person, real_day, extract(epoch from real_day::timestamp at time zone 'America/New_York')::bigint
    from days
    union all
    select person, real_day, extract(epoch from (real_day + 1)::timestamp at time zone 'America/New_York')::bigint
    from days
),

silences as (
    select
        person,
        real_day,
        time as start_time,
        lead(time) over (partition by person, real_day order by time) as end_time
    from times_with_midnights
)

select
    person,
    real_day,
    start_time,
    end_time,
    (end_time - start_time) / 60 as minutes
from silences
where end_time - start_time > {{ var('longest_normal_silence_minutes') }} * 60
