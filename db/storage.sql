-- Supabase Storage: a private bucket for the petition PDFs (PO-0100, PO-0104, PNW-0102, uploads).
-- Run after schema.sql. Private means no public link works; a file is reached only through a rule
-- or a short-lived signed link. Read and upload rules are added once the roles are decided.
-- File path convention: <filing_id>/<form>.pdf, stored in documents.file_path.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('petitions', 'petitions', false, 20971520, array['application/pdf'])
on conflict (id) do nothing;
