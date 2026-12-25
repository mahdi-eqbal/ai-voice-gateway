"""Read-only synthetic voicemail reconciliation. No message bodies, playback or state changes."""
from collections import Counter
import json
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]


def audit(db):
    db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
    rows = db.execute("""select id,status,audio is not null or lease is not null,
        until_at is not null,
        status='processing' and (until_at is null or until_at<=now()),due<now()
        from mailbox_v1 order by created,id""").fetchall()
    totals = Counter()
    actions = []
    tickets = {}
    for event,status,residue,deadline,stalled,late in rows:
        if status in ('ready','processing'):
            totals['waiting'] += 1
            totals['stalled'] += int(stalled)
            totals['waiting_overdue'] += int(bool(late))
        else:
            totals['terminal_timestamp_present'] += int(deadline)
            tickets[uuid.uuid5(event,'voicemail.v1')] = (status,residue,late)
    results = db.execute("""select first.ticket, first.result->>'status', first.action,
        first.event=first.ticket, m.id is not null, m.pcm is not null,
        latest.result->>'status', task.team,task.due<now()
        from events_v1 first
        left join media_v1 m on first.ticket=m.id
        join lateral (select result from events_v1 where ticket=first.ticket
            order by rev desc limit 1) latest on true
        left join lateral (select team,due from desk_tasks_v1 where ticket=first.ticket
            order by version desc limit 1) task on true
        where first.rev=1 and first.ticket=any(%s::uuid[])""",(list(tickets),)).fetchall()
    for ticket,initial,action,matching,media,pcm,current,team,task_late in results:
        status,residue,late = tickets.pop(ticket)
        manual = status=='manual'
        if (status not in ('manual','delivered') or residue or not matching or not media
                or action!='draft' or not current or (manual and (pcm or initial!='callback'))):
            totals['inconsistent'] += 1
            continue
        totals['matched'] += 1
        if manual:
            totals['manual_at_intake'] += 1
        if current in ('cancelled','approved_fixture'):
            totals['closed'] += 1
        elif current in ('callback','acknowledged','audio_hold'):
            overdue = bool(task_late if team else late)
            totals['review'] += 1
            totals['needs_assignment'] += int(not team)
            totals['review_overdue'] += int(overdue)
            actions.append((not overdue, bool(team), ticket.hex[:10]))
        else:
            totals['other_open'] += 1
    totals['inconsistent'] += len(tickets)
    return {'total':len(rows), **totals}, sorted(actions)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--desk']):
        sys.exit('Use --desk for local queue references only')
    sys.path[:0]=[str(ROOT/'runtime/core-isolated/lib'),str(ROOT)]
    import psycopg
    with psycopg.connect(host='127.0.0.1',port=55487,user='voice_lab',dbname='postgres',
                         password=(ROOT/'runtime/db.key').read_text().strip(),connect_timeout=3,
                         options='-c default_transaction_read_only=on -c statement_timeout=4000') as db:
        summary,actions=audit(db)
    print(json.dumps(summary,sort_keys=True))
    if sys.argv[1:]:
        for on_time,assigned,ref in actions:
            print(ref,'scheduled' if assigned else 'unassigned','open' if on_time else 'overdue')
    sys.exit(1 if summary['inconsistent'] else 0)
