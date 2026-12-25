-- phonelock, phonecharge and dark have start and end, so they go in one table

with all_times as (
    select 'phonelock' as sensor, * from {{ source('raw', 'phonelock') }}
    union all
    select 'phonecharge' as sensor, * from {{ source('raw', 'phonecharge') }}
    union all
    select 'dark' as sensor, * from {{ source('raw', 'dark') }}
),

times_with_day as (
    select
        *,
        (to_timestamp(start_time) at time zone 'America/New_York')::date as real_day,
        row_number() over (
            partition by sensor, person, start_time, end_time
            order by file_day
        ) as copy_number
    from all_times
)

select
    times_with_day.sensor,
    times_with_day.person,
    times_with_day.start_time,
    times_with_day.end_time,
    times_with_day.real_day,
    times_with_day.file_day,
    case
        when study_people.person is null then 'unknown_person'
        when end_time < start_time then 'backwards'
        when real_day > file_day then 'wrong_clock'
        when real_day < file_day - {{ var('most_days_late') }} then 'wrong_clock'
        when copy_number > 1 then 'copy'
        when real_day < file_day then 'late'
    end as problem
from times_with_day
left join {{ ref('study_people') }} as study_people
    on study_people.person = times_with_day.person
