-- phone can not be unlocked before it was locked

select *
from {{ ref('phone_times_clean') }}
where end_time < start_time
