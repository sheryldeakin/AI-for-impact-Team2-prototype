-- Database for the guided petition, the clerk queue and the statistics.
-- PostgreSQL (runs as-is in Supabase's SQL editor). Synthetic data only.
--
-- Load order:  schema.sql  ->  catalog.sql (generated)  ->  sample rows.
-- catalog.sql is written by `node tools/make_db.js` from src/petition-data.js. Do not edit it by hand.
--
-- How answers are stored
--   Every checkbox, radio button and dropdown is an option with a fixed numeric id. An answer is a
--   (filing, option) pair in answer_choices, so "how many ticked X" is one indexed count, and a
--   label can be reworded without touching any answer. Typed answers go in answer_text, or in
--   confidential_text when the question belongs to the confidential form (PO-0104).
--   record_no numbers repeated rows (2nd household member, 3rd incident); it is 0 otherwise.

-- ---------------------------------------------------------------- catalog (from the petition)

create table sections (
  id    smallint primary key,
  name  text not null
);

-- One page of the petition. Form-quality rows are kept per step.
create table steps (
  id          text primary key,                -- 'facts', 'pident', 'inc'
  section_id  smallint not null references sections(id),
  title       text not null,
  optional    boolean not null default false,
  sort        smallint not null
);

-- One answerable field. A step can hold several (pident -> pdob, psex, prace).
create table questions (
  id            text primary key,              -- 'facts', 'psex', 'hhPeople.sex', 'inc.what'
  step_id       text not null references steps(id),
  label         text not null,
  answer_type   text not null check (answer_type in ('single', 'multi', 'text')),
  repeatable    boolean not null default false, -- one answer per person / case / incident
  confidential  boolean not null default false, -- printed on PO-0104 only
  sort          smallint not null
);

create table options (
  id           smallint primary key,           -- fixed; kept stable by db/option-ids.json
  question_id  text not null references questions(id),
  code         text not null,                  -- the value the page uses: 'dv', 'stalking'
  label        text not null,
  tier         smallint,                       -- relief only: 1 = today without a hearing, 2, 3
  sort         smallint not null,
  unique (question_id, code)
);

-- ---------------------------------------------------------------- filings (the queue)

create table filings (
  id             uuid primary key default gen_random_uuid(),
  filing_number  text unique not null,         -- 49D02-2611-PO-004201
  county         text,
  route          text not null check (route in ('guided', 'pdf_upload')),
  stage          smallint not null default 2 check (stage between 1 and 9),
  status         text not null default 'queued'
                 check (status in ('queued', 'reviewing', 'returned', 'fixed', 'with_judge', 'decided', 'withdrawn')),
  started_at     timestamptz,                  -- first page of the petition opened
  submitted_at   timestamptz,
  fix_by         date,                         -- typed from the notice, never computed
  update_email   boolean not null default false,
  update_text    boolean not null default false,
  is_sample      boolean not null default true
);
create index filings_status on filings (status, submitted_at);

-- ---------------------------------------------------------------- answers

create table answer_choices (
  filing_id  uuid not null references filings(id) on delete cascade,
  option_id  smallint not null references options(id),
  record_no  smallint not null default 0,
  primary key (filing_id, option_id, record_no)
);
create index answer_choices_option on answer_choices (option_id);

-- Typed answers on the public petition (PO-0100) and notice (PNW-0102).
create table answer_text (
  filing_id    uuid not null references filings(id) on delete cascade,
  question_id  text not null references questions(id),
  record_no    smallint not null default 0,
  value        text not null,
  primary key (filing_id, question_id, record_no)
);

-- Typed answers on the confidential form (PO-0104). Kept apart so access can be locked down
-- separately and the table can be encrypted on its own.
create table confidential_text (
  filing_id    uuid not null references filings(id) on delete cascade,
  question_id  text not null references questions(id),
  record_no    smallint not null default 0,
  value        text not null,
  primary key (filing_id, question_id, record_no)
);

-- ---------------------------------------------------------------- how the form was filled in
-- No answers here, only what happened on each page. This is what the statistics read.

create table form_quality (
  filing_id      uuid not null references filings(id) on delete cascade,
  step_id        text not null references steps(id),
  result         text not null check (result in ('answered', 'blank', 'dont_know', 'skipped', 'not_shown')),
  failed_check   boolean not null default false, -- a requirement on this page was not met at submit
  times_changed  smallint not null default 0,
  times_back     smallint not null default 0,
  seconds_spent  integer not null default 0,
  help_opened    smallint not null default 0,
  word_count     integer,                        -- typed pages only; the words are never kept here
  primary key (filing_id, step_id)
);

-- A petition started but never sent: where the person stopped.
create table abandoned_sessions (
  id            uuid primary key default gen_random_uuid(),
  last_step_id  text references steps(id),
  seconds_spent integer not null,
  route         text not null default 'guided',
  at            timestamptz not null default now()
);

-- ---------------------------------------------------------------- what happens to a filing

create table events (
  id         bigserial primary key,
  filing_id  uuid not null references filings(id) on delete cascade,
  uid        text not null,                    -- U01..U27 in src/tracker-data.js
  reason     text,                             -- a return reason from the permitted list
  detail     text,
  by_role    text not null check (by_role in ('petitioner', 'clerk', 'judge', 'system')),
  at         timestamptz not null default now()
);
create index events_filing on events (filing_id, at);

create table documents (
  id          uuid primary key default gen_random_uuid(),
  filing_id   uuid not null references filings(id) on delete cascade,
  form        text not null check (form in ('PO-0100', 'PO-0104', 'PNW-0102', 'upload')),
  file_path   text not null,                   -- path in file storage (Supabase Storage bucket)
  created_at  timestamptz not null default now()
);

-- Every time someone opens a sealed record.
create table access_log (
  id         bigserial primary key,
  filing_id  uuid not null references filings(id) on delete cascade,
  viewer     text not null,
  what       text not null check (what in ('petition', 'confidential', 'document')),
  at         timestamptz not null default now()
);

-- ---------------------------------------------------------------- views for the statistics
-- Statistics read these, never answer_text or confidential_text.

-- How many filings ticked each option.
create view option_counts as
select q.step_id, o.question_id, o.id as option_id, o.code, o.label, o.tier,
       count(distinct c.filing_id) as filings
from options o
join questions q on q.id = o.question_id
left join answer_choices c on c.option_id = o.id
group by q.step_id, o.question_id, o.id, o.code, o.label, o.tier;

-- Per page: how often it is left blank, marked "I don't know", failed, and how long it takes.
create view step_quality as
select s.id as step_id, s.section_id, s.title,
       count(*) filter (where f.result <> 'not_shown')               as shown,
       count(*) filter (where f.result = 'blank')                    as blank,
       count(*) filter (where f.result = 'dont_know')                as dont_know,
       count(*) filter (where f.failed_check)                        as failed_check,
       percentile_cont(0.5) within group (order by f.seconds_spent)  as median_seconds,
       avg(f.word_count)                                             as avg_words
from steps s
left join form_quality f on f.step_id = s.id
group by s.id, s.section_id, s.title;

-- ---------------------------------------------------------------- access (turn on in Supabase)
-- Row-level security is on for every table holding a filing. Policies are written once roles
-- (petitioner, clerk, analyst) are decided; until then only the service key can read.
alter table filings            enable row level security;
alter table answer_choices     enable row level security;
alter table answer_text        enable row level security;
alter table confidential_text  enable row level security;
alter table form_quality       enable row level security;
alter table abandoned_sessions enable row level security;
alter table events             enable row level security;
alter table documents          enable row level security;
alter table access_log         enable row level security;
