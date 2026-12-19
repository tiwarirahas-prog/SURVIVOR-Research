"""Bounded public research metadata collection and offline catalogue search."""
import argparse
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOLDOUT = date(2026, 8, 1)
MAX_BYTES = 750_000
MAX_ITEMS = 8
ATOM = '{http://www.w3.org/2005/Atom}'
RSS = '{http://purl.org/rss/1.0/}'
DC = '{http://purl.org/dc/elements/1.1/}'
RDF = '{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF'
PARSER_VERSION = 2
CROSSREF = 'https://api.crossref.org/works?' + urlencode({
    'query.bibliographic': 'cryptocurrency returns predictability',
    'filter': 'from-pub-date:2019-01-01,until-pub-date:2026-07-31',
    'rows': MAX_ITEMS, 'select': 'DOI,title,author,published,publisher,URL,license',
})
ARXIV = 'https://export.arxiv.org/api/query?' + urlencode({
    'search_query': 'cat:q-fin.TR AND submittedDate:[202001010000 TO 202607312359]',
    'sortBy': 'submittedDate', 'sortOrder': 'descending', 'max_results': MAX_ITEMS,
})
# Config can select a subset. Changing fetch URLs requires changing this reviewed registry.
SOURCES = {
    'bis': ('rss', 'https://www.bis.org/doclist/wppubls.rss', 'macro, funding, working papers', None),
    'crossref-crypto': ('crossref', CROSSREF, 'crypto, spot returns, empirical research', None),
    'arxiv-quant': ('atom', ARXIV, 'quantitative finance, trading, preprints', None),
    'freqtrade': ('github', 'https://api.github.com/repos/freqtrade/freqtrade/releases?per_page=8',
                  'crypto, FreqAI, backtesting, execution', 'GPL-3.0-only'),
    'lean': ('github', 'https://api.github.com/repos/QuantConnect/Lean/releases?per_page=8',
             'multi-asset, backtesting, execution', 'Apache-2.0'),
    'hummingbot': ('github', 'https://api.github.com/repos/hummingbot/hummingbot/releases?per_page=8',
                   'crypto, execution, order lifecycle', 'Apache-2.0'),
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def now():
    return datetime.now(timezone.utc)


def timestamp(value):
    return value.isoformat(timespec='seconds')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(item):
    return json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def clean(value, limit=400):
    # Store plain display text and remove control characters from external metadata.
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in (value or '')).split())[:limit]


def publication_date(value):
    if not value:
        return None
    try:
        day = date.fromisoformat(value[:10])
    except ValueError:
        try:
            day = parsedate_to_datetime(value).date()
        except (ValueError, TypeError, OverflowError):
            return None
    return day.isoformat()


def published_parts(parts):
    if len(parts) != 3:
        return None
    return date(*parts).isoformat()


def item(key, title, url, authors, published, version=None, licence=None):
    url = url or ''
    link = urlsplit(url)
    if not title or link.scheme != 'https' or not link.hostname or link.username or link.password:
        return None
    return dict(key=clean(str(key), 350), title=clean(title), url=url,
                authors=clean(authors) or None, published=published,
                version=clean(version) or None, licence=clean(licence) or None)


def parse_feed(source, body, limit):
    kind, endpoint, tags, default_licence = SOURCES[source]
    documents = []
    cutoff = HOLDOUT.isoformat()
    if kind in ('github', 'crossref'):
        data = json.loads(body)
        if kind == 'crossref':
            for entry in data['message']['items']:
                day = published_parts(entry.get('published', {}).get('date-parts', [[]])[0])
                if day is None or day >= cutoff:
                    continue
                authors = ', '.join(a.get('name') or ' '.join(
                    a.get(part, '') for part in ('given','family')).strip() for a in entry.get('author', []))
                licence = next((record.get('URL') for record in entry.get('license', [])
                                if record.get('URL')), None)
                doi = entry['DOI']
                documents.append(item(doi, (entry.get('title') or [''])[0],
                                      'https://doi.org/' + doi, authors, day, licence=licence))
        else:
            for release in data:
                if release['draft'] or release['prerelease']:
                    continue
                documents.append(item(release['id'], release['name'] or release['tag_name'],
                                      release['html_url'], release['author']['login'],
                                      publication_date(release['published_at']),
                                      release['tag_name'] + ' | ' + release.get('updated_at', ''),
                                      default_licence))
    else:
        if b'<!DOCTYPE' in body.upper() or b'<!ENTITY' in body.upper():
            raise ValueError('XML declarations with external or expanded entities are refused')
        xml = ElementTree.fromstring(body)
        if kind == 'rss':
            if xml.tag == RDF:
                namespace, entries = RSS, xml.findall(RSS+'item')
            elif xml.tag == 'rss' and xml.find('channel') is not None:
                namespace, entries = '', xml.findall('./channel/item')
            else:
                raise ValueError('Unexpected RSS document')
            for entry in entries:
                day = publication_date(entry.findtext('pubDate') or entry.findtext(DC+'date'))
                if day is None or day >= cutoff:
                    continue
                link = entry.findtext(namespace+'link')
                if not link:
                    continue
                url = urljoin(endpoint, link)
                authors = ', '.join(a.text or '' for a in entry.findall(DC+'creator'))
                documents.append(item(entry.findtext('guid') or url, entry.findtext(namespace+'title'),
                                      url, authors or entry.findtext('author'),
                                      day, licence='BIS publication rights apply'))
        else:
            if xml.tag != ATOM+'feed':
                raise ValueError('Unexpected Atom document')
            for entry in xml.findall(ATOM+'entry'):
                day = publication_date(entry.findtext(ATOM+'published'))
                updated = publication_date(entry.findtext(ATOM+'updated'))
                if day is None or day >= cutoff or (updated and updated >= cutoff):
                    continue
                identifier = entry.findtext(ATOM+'id') or ''
                url = identifier.replace('http://arxiv.org/', 'https://arxiv.org/', 1)
                authors = ', '.join(a.findtext(ATOM+'name') or '' for a in entry.findall(ATOM+'author'))
                documents.append(item(re.sub(r'v[0-9]+$', '', url), entry.findtext(ATOM+'title'),
                                      url, authors, day, entry.findtext(ATOM+'updated')))
    return [dict(row, source=source, tags=tags, evidence=('software_metadata' if kind=='github'
                                                        else 'external_reference_unverified'))
            for row in documents if row][:limit]


SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY, source TEXT NOT NULL, item_key TEXT NOT NULL,
    digest TEXT NOT NULL, metadata TEXT NOT NULL, retrieved_utc TEXT NOT NULL,
    UNIQUE(source,item_key,digest)
);
CREATE TABLE IF NOT EXISTS sources (
    source TEXT PRIMARY KEY, etag TEXT, modified TEXT, body_sha256 TEXT,
    checked_utc TEXT, status TEXT, detail TEXT, retry_utc TEXT, profile TEXT
);
"""


def database():
    path = HERE/'catalogue.sqlite'
    for suffix in ('', '-wal', '-shm', '-journal'):
        candidate = Path(str(path)+suffix)
        if candidate.resolve() != candidate:
            raise ValueError('Catalogue and SQLite side files must be local regular paths')
    db = sqlite3.connect(path, timeout=5)
    try:
        db.executescript(SCHEMA)
        with db:
            if 'profile' not in {row[1] for row in db.execute('PRAGMA table_info(sources)')}:
                db.execute('ALTER TABLE sources ADD COLUMN profile TEXT')
        try:
            db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(title,authors,tags)')
            with db:
                db.execute("""
                    INSERT INTO search_index(rowid,title,authors,tags)
                    SELECT id,json_extract(metadata,'$.title'),json_extract(metadata,'$.authors'),json_extract(metadata,'$.tags')
                    FROM documents WHERE NOT EXISTS (SELECT 1 FROM search_index WHERE rowid=documents.id)
                """)
        except sqlite3.OperationalError as exc:
            if 'no such module: fts5' not in str(exc):
                raise
        return db
    except Exception:
        db.close()
        raise


def latest_predicate():
    return """NOT EXISTS (SELECT 1 FROM documents later WHERE later.source=d.source
            AND later.item_key=d.item_key AND later.id>d.id)"""


def fts_available(db):
    # A database moved from another machine can contain an FTS table unavailable here.
    try:
        db.execute('SELECT rowid FROM search_index LIMIT 1').fetchone()
    except sqlite3.OperationalError as exc:
        if not any(message in str(exc) for message in ('no such table', 'no such module: fts5')):
            raise
        return False
    return True


def update_source(db, source, limit, *, opener=None, clock=now):
    url = SOURCES[source][1]
    profile = digest(canonical([PARSER_VERSION,limit,SOURCES[source]]).encode('utf8'))
    state = db.execute('SELECT etag,modified,body_sha256,retry_utc,profile FROM sources WHERE source=?',
                       (source,)).fetchone() or (None, None, None, None, None)
    etag, modified, old_digest, ready, previous_profile = state
    if previous_profile != profile:
        etag = modified = old_digest = None
    current = clock()
    if ready and datetime.fromisoformat(ready) > current:
        return dict(source=source,status='deferred',retry_utc=ready,added=0)
    request_headers = {'User-Agent':'SURVIVOR-Research/1.0 (bounded public metadata collector)',
                       'Accept':'application/json, application/atom+xml, application/rss+xml, text/xml'}
    if etag:
        request_headers['If-None-Match'] = etag
    if modified:
        request_headers['If-Modified-Since'] = modified
    request = Request(url, headers=request_headers)
    client = opener or build_opener(NoRedirect())
    status, detail, retry, added, skipped = 'unchanged', '', None, 0, 0
    new_digest, validators = old_digest, (etag,modified)
    indexed = fts_available(db)
    try:
        with client.open(request, timeout=12) as response:
            if response.geturl() != url:
                raise ValueError('Unexpected redirect')
            body = response.read(MAX_BYTES+1)
            if len(body)>MAX_BYTES:
                raise ValueError('Source exceeds download limit')
            sha = digest(body)
            if sha!=old_digest:
                records = parse_feed(source, body, limit)
                with db:
                    for record in records:
                        data = canonical(record)
                        cursor = db.execute("""INSERT OR IGNORE INTO documents
                            (source,item_key,digest,metadata,retrieved_utc) VALUES (?,?,?,?,?)""",
                            (source,record['key'],digest(data.encode('utf8')),data,timestamp(current)))
                        if cursor.rowcount:
                            added += 1
                            if indexed:
                                db.execute('INSERT INTO search_index(rowid,title,authors,tags) VALUES(?,?,?,?)',
                                           (cursor.lastrowid,record['title'],record['authors'],record['tags']))
                        else:
                            skipped += 1
                status = 'updated'
                detail = f'{len(records)} permitted records in bounded response'
            new_digest = sha
            validators = (response.headers.get('ETag'),response.headers.get('Last-Modified'))
    except HTTPError as exc:
        with exc:
            if exc.code != 304 or not old_digest:
                status, detail = 'error', f'HTTP {exc.code}'
                if exc.code in (403,429,503):
                    after = exc.headers.get('Retry-After')
                    retry_at = current+timedelta(hours=1)
                    if after:
                        try:
                            retry_at = (current+timedelta(seconds=int(after)) if after.isdigit()
                                        else parsedate_to_datetime(after))
                            if retry_at.tzinfo is None:
                                retry_at = retry_at.replace(tzinfo=timezone.utc)
                            retry_at = max(retry_at,current+timedelta(minutes=1))
                        except (ValueError, TypeError, OverflowError):
                            retry_at = current+timedelta(hours=1)
                    retry = timestamp(retry_at)
    except (OSError, URLError, ValueError, KeyError, TypeError, IndexError, ElementTree.ParseError) as exc:
        status, detail = 'error', f'{type(exc).__name__}: {clean(str(exc),150)}'
    with db:
        db.execute("""INSERT INTO sources VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(source) DO UPDATE SET
                   etag=excluded.etag, modified=excluded.modified, body_sha256=excluded.body_sha256,
                   checked_utc=excluded.checked_utc, status=excluded.status, detail=excluded.detail,
                   retry_utc=excluded.retry_utc, profile=excluded.profile""",
                   (source,*validators,new_digest,timestamp(current),status,detail,retry,profile))
    return dict(source=source,status=status,added=added,duplicates=skipped,detail=detail,retry_utc=retry)


def configuration():
    cfg = json.loads((HERE/'sources.json').read_bytes())
    enabled, limit = cfg['enabled'], cfg['items_per_source']
    if (set(cfg)!={'enabled','items_per_source'} or not isinstance(enabled,list)
            or any(not isinstance(k,str) or k not in SOURCES for k in enabled)
            or len(set(enabled))!=len(enabled) or type(limit) is not int or not 1<=limit<=MAX_ITEMS):
        raise ValueError('Choose unique registry source names and 1 to 8 records per source')
    return enabled,limit


def update(db, selected=None):
    enabled,limit = configuration()
    if selected and selected not in enabled:
        raise ValueError('Source is not enabled')
    return [update_source(db,source,limit) for source in ([selected] if selected else enabled)]


def documents(db, query='', *, queue=False):
    tokens = re.findall(r'[^\W_]+', query.casefold())[:12]
    sql = "SELECT d.metadata,d.retrieved_utc FROM documents d WHERE " + latest_predicate()
    args = []
    if queue:
        sql += " AND json_extract(d.metadata,'$.evidence')='external_reference_unverified'"
    if tokens:
        if fts_available(db):
            sql += ' AND d.id IN (SELECT rowid FROM search_index WHERE search_index MATCH ?)'
            args.append(' AND '.join('"'+word+'"' for word in tokens))
        else:
            sql += ' AND ' + ' AND '.join('instr(lower(d.metadata),?)>0' for _ in tokens)
            args.extend(tokens)
    sql += ' ORDER BY d.id DESC LIMIT 20'
    result = []
    for data,retrieved in db.execute(sql,args):
        record = json.loads(data)
        record.update(retrieved_utc=retrieved,
                      missing_metadata=[k for k in ('authors','published','licence') if not record[k]])
        if queue:
            record.update(review='needs review; no hypothesis or payoff verified')
        result.append(record)
    if query and not queue:
        # Federate with existing notes. Never copy them into the catalogue.
        note = ROOT/'KNOWLEDGE_BASE.md'
        for section in note.read_text(encoding='utf-8').split('\n## ')[1:] if note.is_file() else ():
            if tokens and all(word in section.casefold() for word in tokens):
                heading,_,body = section.partition('\n')
                result.append(dict(title=heading, source='KNOWLEDGE_BASE.md',
                                   evidence='local notes; see cited evidence', excerpt=clean(body,240)))
                if len(result)>=25:
                    break
    return result


def integrity(db):
    failures = [key for key,record,sha in db.execute('SELECT item_key,metadata,digest FROM documents')
                if digest(record.encode('utf8'))!=sha]
    return dict(sqlite_ok=db.execute('PRAGMA quick_check').fetchall()==[('ok',)],
                bad_record_hashes=failures, fts5=fts_available(db),
                versioned_records=db.execute('SELECT COUNT(*) FROM documents').fetchone()[0])


def update_market():
    sys.path.insert(0,str(ROOT))
    import development_update as market
    if market.ROOT!=ROOT or market.BOUNDARY!=HOLDOUT or market.CACHE.resolve()!=market.CACHE:
        raise ValueError('Market updater or development boundary differs from this catalogue')
    for symbol in (*market.ASSETS,'DGS1MO'):
        before = set(market.chunks(symbol))
        # The existing updater requests only the missing part before this exclusive boundary.
        market.update(symbol,HOLDOUT)
        print(symbol, 'updated development cache' if set(market.chunks(symbol))!=before else 'development cache current')


def show(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def show_references(records):
    if not records:
        print('No matching references.')
    for record in records:
        print(f"\n{record['title']}")
        print('  ' + ' | '.join(filter(None,(record.get('authors'),record.get('published'),
                                             record['source'],record['evidence']))))
        if record.get('url'):
            print('  '+record['url'])
        if record.get('excerpt'):
            print('  '+record['excerpt'])
        if record.get('missing_metadata'):
            print('  Missing: '+', '.join(record['missing_metadata']))


def menu(db):
    while True:
        print('\nSURVIVOR research catalogue\n1 Update public research | 2 Search saved research\n'
              '3 View research review queue | 4 Check source errors and integrity\n'
              '5 Update bounded development data | 0 Exit')
        try:
            choice = input('Choose: ').strip()
            if choice=='0':
                return
            if choice=='1':
                show(update(db))
            elif choice=='2':
                show_references(documents(db,input('Search words: ')))
            elif choice=='3':
                show_references(documents(db,queue=True))
            elif choice=='4':
                show(status(db))
            elif choice=='5':
                update_market()
        except (EOFError,KeyboardInterrupt):
            return
        except (OSError,ValueError,sqlite3.Error) as exc:
            print(f'Could not complete: {clean(str(exc))}')


def status(db):
    columns = ('source','checked_utc','status','detail','retry_utc')
    return dict(integrity(db), sources=[dict(zip(columns,row)) for row in
                db.execute('SELECT source,checked_utc,status,detail,retry_utc FROM sources ORDER BY source')])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command')
    commands.add_parser('update').add_argument('--source',choices=tuple(SOURCES))
    commands.add_parser('search').add_argument('query')
    for name in ('review','status','market'):
        commands.add_parser(name)
    args = parser.parse_args()
    if args.command=='market':
        update_market()
        return
    with closing(database()) as db:
        if args.command=='update':
            results = update(db,args.source)
            show(results)
            return int(any(row['status']=='error' for row in results))
        if args.command=='search':
            show(documents(db,args.query))
        if args.command=='review':
            show(documents(db,queue=True))
        if args.command=='status':
            result = status(db)
            show(result)
            return int(not result['sqlite_ok'] or bool(result['bad_record_hashes']))
        if args.command is None:
            menu(db)


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, sqlite3.Error) as exc:
        sys.exit(f'Could not complete: {clean(str(exc))}')
