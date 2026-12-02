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
  free_text     boolean not null default false, -- a box for the filer's own words (incidents, other relief)
  redact_as     text,                           -- identifies someone: the label that replaces it, e.g. 'RESPONDENT'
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

-- ---------------------------------------------------------------- hidden-name examples (level 2)
-- Free-text answers with every name, address, phone, email, date and number swapped for a label:
-- "[RESPONDENT] came to [ADDRESS] on [DATE]". Used to see WHY a page goes wrong, by a few named staff.
--   * No filing id and no exact time, so an example cannot be traced back to a filing.
--   * Made automatically by make_redacted_samples(); a person must check each one before it can be
--     read (reviewed = true), because a name typed only in the story ("my brother Mike") is not caught.
--   * Every opening is recorded in redacted_access_log.

create table redacted_samples (
  id            uuid primary key default gen_random_uuid(),
  question_id   text not null references questions(id),
  route         text not null check (route in ('guided', 'pdf_upload')),
  week          date not null,                   -- week the filing came in, not the day
  value         text not null,                   -- the text with labels in place of identifying details
  method        text not null default 'known_values+patterns',
  reviewed      boolean not null default false,
  reviewed_by   text,
  reviewed_at   timestamptz
);

create table redacted_access_log (
  id         bigserial primary key,
  sample_id  uuid not null references redacted_samples(id) on delete cascade,
  viewer     text not null,
  at         timestamptz not null default now()
);

-- Replaces, in one piece of text, every identifying value this filing gave anywhere in the petition
-- (whole value, and each word of a name), then anything shaped like an email, SSN, phone, date or
-- street address.
create function redact_text(f uuid, t text) returns text language plpgsql stable as $$
declare
  r record;
  w text;
begin
  for r in
    select a.value, q.redact_as from (
      select question_id, value from answer_text where filing_id = f
      union all
      select question_id, value from confidential_text where filing_id = f
    ) a join questions q on q.id = a.question_id
    where q.redact_as is not null and length(trim(a.value)) > 1
    order by length(a.value) desc
  loop
    t := regexp_replace(t, regexp_replace(trim(r.value), '([.\\+*?^$()\[\]{}|/-])', '\\\1', 'g'), '[' || r.redact_as || ']', 'gi');
    if r.redact_as in ('PETITIONER', 'RESPONDENT', 'PERSON') then
      foreach w in array regexp_split_to_array(trim(r.value), '[\s,]+') loop
        if length(w) >= 3 then
          t := regexp_replace(t, '\m' || regexp_replace(w, '([.\\+*?^$()\[\]{}|/-])', '\\\1', 'g') || '\M', '[' || r.redact_as || ']', 'gi');
        end if;
      end loop;
    end if;
  end loop;
  t := regexp_replace(t, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', '[EMAIL]', 'g');
  t := regexp_replace(t, '\m\d{3}-\d{2}-\d{4}\M', '[SSN]', 'g');
  t := regexp_replace(t, '\(?\m\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}\M', '[PHONE]', 'g');
  t := regexp_replace(t, '\m\d{1,2}/\d{1,2}/\d{2,4}\M', '[DATE]', 'g');
  t := regexp_replace(t, '\m\d+\s+(\w+\s+){1,3}(street|st|avenue|ave|road|rd|drive|dr|lane|ln|boulevard|blvd|court|ct|way|place|pl)\M\.?', '[ADDRESS]', 'gi');
  return t;
end $$;

-- Makes the hidden-name examples for one filing, from its free-text answers on the public petition.
-- Returns how many were made. They wait for a person to check them.
create function make_redacted_samples(f uuid) returns integer language plpgsql as $$
declare n integer;
begin
  insert into redacted_samples (question_id, route, week, value)
  select a.question_id, fl.route, date_trunc('week', coalesce(fl.submitted_at, now()))::date, redact_text(f, a.value)
  from answer_text a
  join questions q on q.id = a.question_id
  join filings fl on fl.id = a.filing_id
  where a.filing_id = f and q.free_text and q.redact_as is null and not q.confidential and length(trim(a.value)) > 0;
  get diagnostics n = row_count;
  return n;
end $$;

-- What reviewers may read: checked examples only.
create view redacted_for_review with (security_invoker = true) as
select s.id, q.step_id, s.question_id, q.label, s.route, s.week, s.value
from redacted_samples s join questions q on q.id = s.question_id
where s.reviewed;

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
-- Fewer than 10: any count from 1 to 9 is shown as null with fewer_than_10 = true, and a page seen
-- by fewer than 10 filings shows no figures at all, so nobody can be picked out in a small county
-- or week. 0 is shown, because it says nothing about anyone.

-- How many filings ticked each option.
create view option_counts with (security_invoker = true) as
select step_id, question_id, option_id, code, label, tier,
       case when n between 1 and 9 then null else n end as filings,
       n between 1 and 9                                  as fewer_than_10
from (
  select q.step_id, o.question_id, o.id as option_id, o.code, o.label, o.tier, o.sort,
         count(distinct c.filing_id) as n
  from options o
  join questions q on q.id = o.question_id
  left join answer_choices c on c.option_id = o.id
  group by q.step_id, o.question_id, o.id, o.code, o.label, o.tier, o.sort
) t;

-- Per page: how often it is left blank, marked "I don't know", failed, and how long it takes.
create view step_quality with (security_invoker = true) as
select step_id, section_id, title,
       case when shown between 1 and 9 then null else shown end as shown,
       shown between 1 and 9                                     as fewer_than_10,
       case when shown >= 10 then blank end                      as blank,
       case when shown >= 10 then dont_know end                  as dont_know,
       case when shown >= 10 then failed_check end               as failed_check,
       case when shown >= 10 then median_seconds end             as median_seconds,
       case when shown >= 10 then avg_words end                  as avg_words
from (
  select s.id as step_id, s.section_id, s.title,
         count(f.step_id) filter (where f.result <> 'not_shown')       as shown,
         count(*) filter (where f.result = 'blank')                    as blank,
         count(*) filter (where f.result = 'dont_know')                as dont_know,
         count(*) filter (where f.failed_check)                        as failed_check,
         percentile_cont(0.5) within group (order by f.seconds_spent)  as median_seconds,
         round(avg(f.word_count))                                      as avg_words
  from steps s
  left join form_quality f on f.step_id = s.id
  group by s.id, s.section_id, s.title
) t;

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
alter table redacted_samples   enable row level security;
alter table redacted_access_log enable row level security;

-- Views run as the person reading them (security_invoker above), so they obey the same locks as
-- the tables. Without it a Postgres view reads as its owner and skips row-level security, and
-- Supabase would serve it to anyone holding the website's public key.

-- Functions: nobody may call them through the website until a rule says who. The service key
-- (Supabase dashboard, server code) still can.
revoke execute on function redact_text(uuid, text)     from public;
revoke execute on function make_redacted_samples(uuid) from public;
do $$
begin
  if exists (select 1 from pg_roles where rolname = 'anon') then
    revoke execute on function redact_text(uuid, text)     from anon, authenticated;
    revoke execute on function make_redacted_samples(uuid) from anon, authenticated;
    revoke all on redacted_for_review, option_counts, step_quality from anon;
  end if;
end $$;
