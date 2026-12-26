-- rows that nobody should use, with reason
-- nothing is deleted, so everybody can look again

{{ config(materialized='view') }}

select
    person,
    time,
    activity,
    file_day,
    problem
from {{ ref('activity_checked') }}
where problem != 'late'
