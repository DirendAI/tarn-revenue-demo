-- The app's database, loaded from app/*.csv. Runs once when the container is new.

create table workspaces (
    id          integer primary key,
    name        text,
    owner_email text,
    created_at  date
);

create table daily_activity (
    workspace_id integer not null references workspaces,
    day          date not null,
    active_users integer,
    api_calls    integer,
    primary key (workspace_id, day)
);

copy workspaces from '/data/app_workspaces.csv' with (format csv, header true);
copy daily_activity from '/data/app_daily_activity.csv' with (format csv, header true);

create role app_reader login password 'app_reader';
grant select on all tables in schema public to app_reader;
