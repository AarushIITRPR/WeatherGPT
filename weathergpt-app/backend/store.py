import json, os, sqlite3, uuid
from pathlib import Path
from .models import Farm, now

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv('WEATHERGPT_DB', str(ROOT/'data/weather.db')))

def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=20)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA journal_mode=WAL')
    return c

def init():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, kind TEXT NOT NULL, parent TEXT, created TEXT NOT NULL, body TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS by_kind ON records(kind,created);
        CREATE INDEX IF NOT EXISTS by_parent ON records(parent,kind);
        ''')
    if not listing('farm'):
        save('farm',Farm().model_dump(),id='demo-farm')

def save(kind, body, parent=None, id=None):
    id=id or str(uuid.uuid4())
    created=now()
    with connect() as c:
        previous=c.execute('SELECT created FROM records WHERE id=?',(id,)).fetchone()
        if previous: created=previous['created']
        c.execute('INSERT OR REPLACE INTO records VALUES(?,?,?,?,?)',(id,kind,parent,created,json.dumps(body,ensure_ascii=False)))
    return {'id':id,'created_at':created,**body}

def get(id,kind=None):
    with connect() as c:
        r=c.execute('SELECT * FROM records WHERE id=?',(id,)).fetchone()
    if r is None or (kind and r['kind']!=kind):return None
    return {'id':r['id'],'created_at':r['created'],**json.loads(r['body'])}

def listing(kind,parent=None,limit=200):
    with connect() as c:
        if parent is None:
            rows=c.execute('SELECT * FROM records WHERE kind=? ORDER BY created DESC LIMIT ?',(kind,limit)).fetchall()
        else:
            rows=c.execute('SELECT * FROM records WHERE kind=? AND parent=? ORDER BY created DESC LIMIT ?',(kind,parent,limit)).fetchall()
    return [{'id':r['id'],'created_at':r['created'],**json.loads(r['body'])} for r in rows]

def delete(id):
    with connect() as c:c.execute('DELETE FROM records WHERE id=?',(id,))
