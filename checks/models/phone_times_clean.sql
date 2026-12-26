{{ config(materialized='view') }}

select
    sensor,
    person,
    real_day as day,
    start_time,
    end_time,
    (end_time - start_time) / 60 as minutes,
    problem is not null as came_late
from {{ ref('phone_times_checked') }}
where problem is null
    or problem = 'late'
