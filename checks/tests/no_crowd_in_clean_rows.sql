-- after cleaning no 4 minutes have two times too many rows

select
    person,
    time / 240 as four_minutes,
    count(*) as number_of_rows
from {{ ref('activity_clean') }}
group by person, time / 240
having count(*) >= {{ var('normal_rows_in_four_minutes') }} * 1.6
