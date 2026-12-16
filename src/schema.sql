CREATE TABLE IF NOT EXISTS events_v1(
 id bigint generated always as identity primary key,
 actor text NOT NULL, event uuid NOT NULL, fingerprint text NOT NULL,
 ticket uuid NOT NULL, rev integer NOT NULL, action text NOT NULL,
 result jsonb NOT NULL, created timestamptz NOT NULL DEFAULT now(),
 UNIQUE(actor,event), UNIQUE(ticket,rev));
CREATE UNIQUE INDEX IF NOT EXISTS one_receipt ON events_v1(ticket) WHERE action='approve';
CREATE TABLE IF NOT EXISTS media_v1(
 id uuid primary key, actor text NOT NULL, digest text NOT NULL, pcm bytea,
 result jsonb, created timestamptz default now());
