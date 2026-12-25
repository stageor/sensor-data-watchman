-- every row of activity gets one more column, problem
-- problem is empty when row is good

with activity_rows as (
    select
        person,
        time,
        activity,
        file_day,
        (to_timestamp(time) at time zone 'America/New_York')::date as real_day,
        -- first row gets 1, same row again gets 2, 3 and so on
        row_number() over (
            partition by person, time, activity
            order by file_day
        ) as copy_number
    from {{ source('raw', 'activity') }}
)

select
    activity_rows.person,
    activity_rows.time,
    activity_rows.activity,
    activity_rows.real_day,
    activity_rows.file_day,
    case
        when study_people.person is null then 'unknown_person'
        when activity_rows.activity not in (0, 1, 2, 3) then 'impossible_value'
        when real_day > file_day then 'wrong_clock'
        when real_day < file_day - {{ var('most_days_late') }} then 'wrong_clock'
        when copy_number > 1 then 'copy'
        when real_day < file_day then 'late'
    end as problem
from activity_rows
left join {{ ref('study_people') }} as study_people
    on study_people.person = activity_rows.person
