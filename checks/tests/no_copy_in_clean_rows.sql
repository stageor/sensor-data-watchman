-- same person, same second and same activity can be there only one time

select
    person,
    time,
    activity,
    count(*) as number_of_rows
from {{ ref('activity_clean') }}
group by person, time, activity
having count(*) > 1
