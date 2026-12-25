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
),

-- part 1: questions that need only one row
simple_checks as (
    select
        activity_rows.*,
        case
            when study_people.person is null then 'unknown_person'
            when activity_rows.activity not in (0, 1, 2, 3) then 'impossible_value'
            when real_day > file_day then 'wrong_clock'
            when real_day < file_day - {{ var('most_days_late') }} then 'wrong_clock'
            when copy_number > 1 then 'copy'
        end as simple_problem
    from activity_rows
    left join {{ ref('study_people') }} as study_people
        on study_people.person = activity_rows.person
),

-- part 2: count rows in every 4 minutes, because phone writes one minute and rests three
-- 240 is number of seconds in 4 minutes
rows_with_place as (
    select
        *,
        count(*) over (
            partition by person, time / 240, simple_problem is null
        ) as rows_in_four_minutes,
        row_number() over (
            partition by person, time / 240, simple_problem is null
            order by time, activity
        ) as place_in_four_minutes
    from simple_checks
),

-- normal is 23 rows. 46 rows mean two times too many, 69 rows mean three times
rows_with_times as (
    select
        *,
        greatest(round(rows_in_four_minutes / {{ var('normal_rows_in_four_minutes') }}.0), 1)::integer as times_too_many
    from rows_with_place
)

select
    person,
    time,
    activity,
    real_day,
    file_day,
    case
        when simple_problem is not null then simple_problem
        -- when it is two times too many, only every second row stays
        when (place_in_four_minutes - 1) % times_too_many != 0 then 'too_many_rows'
        when real_day < file_day then 'late'
    end as problem
from rows_with_times
