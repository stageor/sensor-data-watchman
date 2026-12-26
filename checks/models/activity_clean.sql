-- rows that people can use
-- late rows are good rows, they only came on other day, so they stay

{{ config(materialized='view') }}

select
    person,
    real_day as day,
    time,
    to_timestamp(time) at time zone 'America/New_York' as local_time,
    activity,
    case activity
        when 0 then 'still'
        when 1 then 'walking'
        when 2 then 'running'
        when 3 then 'not known'
    end as activity_name,
    problem is not null as came_late
from {{ ref('activity_checked') }}
where problem is null
    or problem = 'late'
