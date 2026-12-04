-- Clears everything db/schema.sql has ever created, in any version, so it can be run again from the start.
-- Run it in Supabase's SQL editor, then schema.sql, catalog.sql, words.sql, storage.sql, samples.sql, demo.sql.
--
-- It DELETES every filing, answer and log row in these tables. Use it only on a project holding
-- made-up data. It touches nothing else in the project: only the objects named below, and the
-- schema "private" only if nothing else is left in it.
-- The petitions storage bucket and any files in it are kept; storage.sql leaves an existing bucket as it is.
-- Its access rules go with the helper functions they use, and storage.sql makes them again.

begin;

-- Views and functions first (dropping the tables would take the views with them, but this says so).
drop view if exists option_counts, step_quality, redacted_for_review, usability_summary, usability_steps cascade;
drop function if exists redact_text(uuid, text) cascade;
drop function if exists make_redacted_samples(uuid) cascade;
drop function if exists demo_queue() cascade;
drop function if exists demo_field(text, integer, text) cascade;
drop function if exists record_usability_run(boolean, text, text, integer, integer, integer, text, integer) cascade;

-- Tables, children before parents. cascade also removes their indexes, triggers and access rules.
drop table if exists
  redacted_access_log, redacted_samples, access_log, documents, events, abandoned_sessions, usability_runs,
  form_quality, confidential_text, confidential_choices, answer_text, answer_choices, filings,
  demo_fields, options, questions, steps, sections, redact_keep, common_words
  cascade;

-- Helper functions that schema.sql keeps in the schema "private".
drop function if exists
  private.staff_role(), private.is_court(), private.my_filing(uuid), private.my_open_filing(uuid),
  private.petitioner_filing_change(), private.answer_in_right_table(), private.re_escape(text),
  private.kept_place(text, text), private.filing_of(text), private.is_upload(text)
  cascade;
do $$
begin
  if exists (select 1 from pg_namespace where nspname = 'private')
     and not exists (select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'private')
     and not exists (select 1 from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname = 'private')
     and not exists (select 1 from pg_type t join pg_namespace n on n.oid = t.typnamespace where n.nspname = 'private') then
    drop schema private;
  end if;
end $$;

commit;
