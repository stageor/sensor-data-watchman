-- what goes in must come out: raw rows = clean rows + rejected rows
-- test is good when this gives back nothing

with counts as (
    select
        (select count(*) from {{ source('raw', 'activity') }}) as rows_came,
        (select count(*) from {{ ref('activity_clean') }}) as rows_clean,
        (select count(*) from {{ ref('activity_rejected') }}) as rows_rejected
)

select *
from counts
where rows_came != rows_clean + rows_rejected
