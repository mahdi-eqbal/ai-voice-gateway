CREATE TABLE IF NOT EXISTS events_v1(
 id bigint generated always as identity primary key,
 actor text NOT NULL, event uuid NOT NULL, fingerprint text NOT NULL,
 ticket uuid NOT NULL, rev integer NOT NULL, action text NOT NULL,
 result jsonb NOT NULL, created timestamptz NOT NULL DEFAULT now(),
 UNIQUE(actor,event), UNIQUE(ticket,rev));
CREATE UNIQUE INDEX IF NOT EXISTS one_receipt ON events_v1(ticket) WHERE action='approve';
CREATE TABLE IF NOT EXISTS phone_fixture_v1(
 call_id uuid PRIMARY KEY, outcome text NOT NULL, media_digest text NOT NULL,
 route text NOT NULL, ticket uuid UNIQUE, created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS media_v1(
 id uuid primary key, actor text NOT NULL, digest text NOT NULL, pcm bytea,
 result jsonb, created timestamptz default now());
CREATE TABLE IF NOT EXISTS demo_invites(
 token_hash text PRIMARY KEY, ticket uuid UNIQUE NOT NULL,
 expires timestamptz NOT NULL DEFAULT now() + interval '30 minutes');
ALTER TABLE demo_invites ADD COLUMN IF NOT EXISTS voice_turns integer NOT NULL DEFAULT 0;
ALTER TABLE demo_invites ADD COLUMN IF NOT EXISTS voice_state jsonb;
CREATE TABLE IF NOT EXISTS desk_tasks_v1(
 ticket uuid NOT NULL, version integer NOT NULL, rev integer NOT NULL,
 team text NOT NULL, task text NOT NULL, due timestamptz NOT NULL,
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(ticket,version), FOREIGN KEY(ticket,rev) REFERENCES events_v1(ticket,rev));
ALTER TABLE desk_tasks_v1 ADD COLUMN IF NOT EXISTS account text;
CREATE OR REPLACE VIEW desk_open_v1 AS
 SELECT q.ticket,t.version,t.team,t.task,t.due,t.due<=now() AS overdue
 FROM (SELECT DISTINCT ON(ticket) ticket,result FROM events_v1 ORDER BY ticket,rev DESC) q
 LEFT JOIN (SELECT DISTINCT ON(ticket) * FROM desk_tasks_v1 ORDER BY ticket,version DESC) t USING(ticket)
 WHERE q.result->>'status' NOT IN ('cancelled','approved_fixture');
