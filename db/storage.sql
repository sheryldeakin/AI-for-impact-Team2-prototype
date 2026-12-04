-- Supabase Storage: a private bucket for the petition PDFs (PO-0100, PO-0104, PNW-0102, uploads), and
-- who may reach them. Run after schema.sql; safe to run again.
-- Private means no public link works: a file is reached only through the rules below, or through a
-- short-lived signed link that server code makes with the service key.
--
-- File paths: <filing_id>/<name>.pdf, stored in documents.file_path.
--   <filing_id>/PO-0100.pdf, PO-0104.pdf, PNW-0102.pdf   the court's forms, written by server code
--   <filing_id>/upload<anything>.pdf                     what the petitioner uploads
--
-- Who may do what (the service key passes every rule):
--   not signed in   nothing
--   petitioner      read the files of their own filing; while it is open (not sent, or returned),
--                   add, replace and remove their own uploads. Never the court's forms.
--   clerk, judge    read every file. Opening the confidential form (PO-0104) should go in access_log.
--   analyst         nothing
-- Supabase keeps row-level security on for storage.objects, so anything not allowed here is refused.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('petitions', 'petitions', false, 20971520, array['application/pdf'])
on conflict (id) do nothing;

-- private.filing_of() and private.is_upload() are in schema.sql.
drop policy if exists petitions_petitioner_reads   on storage.objects;
drop policy if exists petitions_petitioner_adds    on storage.objects;
drop policy if exists petitions_petitioner_changes on storage.objects;
drop policy if exists petitions_petitioner_removes on storage.objects;
drop policy if exists petitions_court_reads        on storage.objects;

create policy petitions_petitioner_reads on storage.objects for select to authenticated
  using (bucket_id = 'petitions' and private.my_filing(private.filing_of(name)));
create policy petitions_petitioner_adds on storage.objects for insert to authenticated
  with check (bucket_id = 'petitions' and private.is_upload(name) and private.my_open_filing(private.filing_of(name)));
create policy petitions_petitioner_changes on storage.objects for update to authenticated
  using      (bucket_id = 'petitions' and private.is_upload(name) and private.my_open_filing(private.filing_of(name)))
  with check (bucket_id = 'petitions' and private.is_upload(name) and private.my_open_filing(private.filing_of(name)));
create policy petitions_petitioner_removes on storage.objects for delete to authenticated
  using (bucket_id = 'petitions' and private.is_upload(name) and private.my_open_filing(private.filing_of(name)));
create policy petitions_court_reads on storage.objects for select to authenticated
  using (bucket_id = 'petitions' and private.is_court());
