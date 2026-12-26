{{ config(materialized='view') }}

select
    sensor,
    person,
    start_time,
    end_time,
    file_day,
    problem
from {{ ref('phone_times_checked') }}
where problem != 'late'
