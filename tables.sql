-- raw means rows are here exactly as they came, also wrong ones
create schema if not exists raw;

-- file_day says from which day folder row came
create table if not exists raw.activity (
    person integer,
    time bigint,
    activity integer,
    file_day date
);

create table if not exists raw.phonelock (
    person integer,
    start_time bigint,
    end_time bigint,
    file_day date
);

create table if not exists raw.phonecharge (
    person integer,
    start_time bigint,
    end_time bigint,
    file_day date
);

create table if not exists raw.dark (
    person integer,
    start_time bigint,
    end_time bigint,
    file_day date
);

-- with index database finds one day fast, without reading all rows
create index if not exists activity_file_day on raw.activity (file_day);
