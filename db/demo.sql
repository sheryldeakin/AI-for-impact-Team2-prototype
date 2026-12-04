-- The security levels demo (src/demo-levels.js, at the top of Clerk review). Run after samples.sql;
-- safe to run again.
--
-- Each field on the demo panel belongs to a level:
--   1  form stats: counts only, across the sample filings, and the usability runs in usability_runs
--   2  hidden-name examples: typed answers with names, addresses and dates replaced by labels
--   3  the full petition of one sample filing, the confidential form included
-- The page loads the field list (labels and levels, no values) from demo_fields. A value is fetched
-- only when someone clicks its ⓘ, through demo_field(), which refuses a field above the level asked
-- for. So nothing above the chosen level is in the page.
--
-- demo_field() reads only the ten sample filings (is_sample, and filing numbers ending
-- -PO-900001 to -PO-900010) and only the hidden-name examples this file marks as checked by 'demo'.
-- Every value it can return is made up.

begin;

drop function if exists demo_field(text, integer, text);
drop table if exists demo_fields;

create table demo_fields (
  id            text primary key,
  grp           text not null check (grp in ('stats', 'examples', 'petition')),
  level         smallint not null check (level between 1 and 3),
  label         text not null,
  question_id   text references questions(id),   -- examples and petition fields: the question shown
  parts         text[],                          -- a petition field made of several answers (a name, an address), in order
  joiner        text not null default ' ',       -- put between the parts
  confidential  boolean not null default false,  -- on the confidential form (PO-0104)
  sort          smallint not null
);

insert into demo_fields (id, grp, level, label, question_id, confidential, sort) values
  ('filings',     'stats',    1, 'Sample filings',                               null,          false,  1),
  ('completion',  'stats',    1, 'Completion rate',                              null,          false,  2),
  ('avg_time',    'stats',    1, 'Average time to finish',                       null,          false,  3),
  ('avg_words',   'stats',    1, 'Average words per incident description',       null,          false,  4),
  ('avg_chars',   'stats',    1, 'Average characters per incident description',  null,          false,  5),
  ('starts',      'stats',    1, 'Where runs started',                           null,          false,  6),
  ('stops',       'stats',    1, 'Where unfinished runs stopped',                null,          false,  7),
  ('orders',      'stats',    1, 'Kind of order asked for',                      null,          false,  8),
  ('relief',      'stats',    1, 'Most-requested orders',                        null,          false,  9),
  ('ex_what',     'examples', 2, 'What happened',                                'inc.what',    false, 10),
  ('ex_place',    'examples', 2, 'Where it happened',                            'inc.place',   false, 11),
  ('ex_present',  'examples', 2, 'Who was there',                                'inc.present', false, 12),
  ('pname',       'petition', 3, 'Petitioner''s name',                           null,          false, 13),
  ('rname',       'petition', 3, 'Respondent''s name',                           null,          false, 14),
  ('inc_what',    'petition', 3, 'What happened',                                'inc.what',    false, 15),
  ('inc_present', 'petition', 3, 'Who was there',                                'inc.present', false, 16),
  ('phome',       'petition', 3, 'Home address',                                 null,          true,  17),
  ('pdob',        'petition', 3, 'Date of birth',                                'pdob',        true,  18),
  ('pcell',       'petition', 3, 'Cell phone',                                   'pcell',       true,  19),
  ('privEmail',   'petition', 3, 'Private email',                                'privEmail',   true,  20),
  ('raddr',       'petition', 3, 'Respondent''s address',                        null,          true,  21);

-- Names and addresses are several answers each (first, middle and last name; street, unit, city,
-- state, ZIP), shown as one line.
update demo_fields set parts = array['pfirst', 'pmiddle', 'plast'] where id = 'pname';
update demo_fields set parts = array['rfirst', 'rmiddle', 'rlast'] where id = 'rname';
update demo_fields set parts = array['phomeStreet', 'phomeUnit', 'phomeCity', 'phomeState', 'phomeZip'], joiner = ', ' where id = 'phome';
update demo_fields set parts = array['raddrStreet', 'raddrUnit', 'raddrCity', 'raddrState', 'raddrZip'], joiner = ', ' where id = 'raddr';

-- The labels and levels are public: the page shows them before any value.
alter table demo_fields enable row level security;
grant select on demo_fields to anon, authenticated;
create policy anyone_reads on demo_fields for select to anon, authenticated using (true);

-- Level 2: hidden-name examples from the sample filings, marked checked by 'demo'. Only these are
-- shown; an example made or checked any other way never is.
delete from redacted_samples where reviewed_by = 'demo';
do $$
declare before uuid[];
begin
  select coalesce(array_agg(id), '{}') into before from redacted_samples;
  perform make_redacted_samples(f.id)
  from filings f
  where f.is_sample and f.filing_number ~ '^[0-9]{2}D01-[0-9]{4}-PO-9000(0[1-9]|10)$';
  update redacted_samples set reviewed = true, reviewed_by = 'demo', reviewed_at = now()
  where not (id = any(before));
end $$;

-- One field's value, as lines of text. p_level is the level picked on the page; p_filing is the
-- sample filing for level 3 fields.
create function demo_field(p_field text, p_level integer, p_filing text default null)
returns setof text language plpgsql stable security definer set search_path = '' as $$
declare
  fd public.demo_fields;
  fid uuid;
  sm record;
  n_samples integer;
begin
  select * into fd from public.demo_fields where id = p_field;
  if not found then raise exception 'No such demo field: %', p_field; end if;
  if p_level is null or p_level not between 1 and 3 then raise exception 'Pick a level from 1 to 3'; end if;
  if fd.level > p_level then raise exception 'Level % only', fd.level; end if;

  select count(*) into n_samples from public.filings f
  where f.is_sample and f.filing_number ~ '^[0-9]{2}D01-[0-9]{4}-PO-9000(0[1-9]|10)$';

  -- Level 1: counts only.
  if fd.grp = 'stats' then
    select * into sm from public.usability_summary where source = 'all';
    if p_field = 'filings' then
      return next n_samples::text;
    elsif p_field in ('completion', 'avg_time', 'avg_words', 'avg_chars', 'starts', 'stops') and coalesce(sm.runs, 0) = 0 then
      return next 'No runs yet';
    elsif p_field = 'completion' then
      return next sm.completion_rate_pct || '% (' || sm.completed || ' of ' || sm.runs || ' runs finished)';
    elsif p_field = 'avg_time' then
      return next coalesce(sm.avg_minutes_to_complete || ' minutes (' || sm.avg_seconds_to_complete || ' seconds)', 'No finished runs yet');
    elsif p_field = 'avg_words' then
      return next coalesce(sm.avg_words_per_incident || ' words', 'No incident descriptions in the runs yet');
    elsif p_field = 'avg_chars' then
      return next coalesce(sm.avg_chars_per_incident || ' characters', 'No incident descriptions in the runs yet');
    elsif p_field = 'starts' then
      return query select u.title || ': ' || u.started from public.usability_steps u where u.started > 0 order by u.started desc, u.title;
    elsif p_field = 'stops' then
      if not exists (select 1 from public.usability_steps u where u.stopped > 0) then return next 'No unfinished runs yet'; end if;
      return query select u.title || ': ' || u.stopped from public.usability_steps u where u.stopped > 0 order by u.stopped desc, u.title;
    elsif p_field in ('orders', 'relief') then
      -- How many sample filings picked each option, with the fewer-than-10 rule of option_counts:
      -- a count from 1 to 9 is not shown.
      return query
        with c as (
          select o.label, o.sort, count(distinct a.filing_id) as n
          from public.options o
          left join public.answer_choices a on a.option_id = o.id
            and a.filing_id in (select f.id from public.filings f
                                where f.is_sample and f.filing_number ~ '^[0-9]{2}D01-[0-9]{4}-PO-9000(0[1-9]|10)$')
          where o.question_id = case p_field when 'orders' then 'reason' else 'relief' end
          group by o.label, o.sort
        )
        select x.line from (
          select 0 as k, c.sort, c.label || ': ' || case when c.n between 1 and 9 then 'fewer than 10, hidden' else c.n || ' of ' || n_samples end as line
          from c where p_field = 'orders' or c.n >= 10
          union all
          select 1, 0, count(*) || ' other orders: fewer than 10 filings each, hidden'
          from c where p_field = 'relief' and c.n between 1 and 9 having count(*) > 0
        ) x order by x.k, x.sort;
    end if;
    return;
  end if;

  -- Level 2: checked hidden-name examples. They carry no filing, only the week it came in.
  if fd.grp = 'examples' then
    return query
      select v.value from public.redacted_for_review v
      join public.redacted_samples s on s.id = v.id
      where s.reviewed_by = 'demo' and v.question_id = fd.question_id
      order by v.week, v.value;
    return;
  end if;

  -- Level 3: one sample filing's answers.
  select f.id into fid from public.filings f
  where f.filing_number = p_filing and f.is_sample
    and f.filing_number ~ '^[0-9]{2}D01-[0-9]{4}-PO-9000(0[1-9]|10)$';
  if fid is null then raise exception 'Pick one of the sample filings'; end if;
  if fd.parts is not null then
    return query
      select string_agg(a.value, fd.joiner order by array_position(fd.parts, a.question_id))
      from (select t.question_id, t.value from public.answer_text t where t.filing_id = fid and t.question_id = any(fd.parts) and t.record_no = 0
            union all
            select t.question_id, t.value from public.confidential_text t where t.filing_id = fid and t.question_id = any(fd.parts) and t.record_no = 0) a
      where length(trim(a.value)) > 0
      having count(*) > 0;
    if not found then return next 'Not answered'; end if;
    return;
  end if;
  return query
    select case when count(*) over () > 1 then 'Incident ' || (a.record_no + 1) || ': ' else '' end || a.value
    from (select t.record_no, t.value from public.answer_text t where t.filing_id = fid and t.question_id = fd.question_id
          union all
          select t.record_no, t.value from public.confidential_text t where t.filing_id = fid and t.question_id = fd.question_id) a
    order by a.record_no;
  if not found then return next 'Not answered'; end if;
end $$;
revoke all on function demo_field(text, integer, text) from public;
grant execute on function demo_field(text, integer, text) to anon, authenticated;

commit;
