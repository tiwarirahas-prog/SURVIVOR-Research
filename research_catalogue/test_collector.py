import io
import json
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import collector

START = datetime(2026, 7, 19, tzinfo=timezone.utc)
RELEASE = dict(id=1, draft=False, prerelease=False, name='Causal signal testing',
               tag_name='v1', updated_at='2025-01-02T00:00:00Z', published_at='2025-01-01T00:00:00Z',
               html_url='https://github.com/freqtrade/freqtrade/releases/tag/v1',author={'login':'maintainer'})


class Response(io.BytesIO):
    def __init__(self, body, source):
        super().__init__(body)
        self.url = collector.SOURCES[source][1]
        self.headers = {'ETag':'"etag-1"'}

    def geturl(self):
        return self.url


class Scripted:
    def __init__(self, *replies):
        self.replies = iter(replies)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply


class CollectorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=collector.HERE)
        self.addCleanup(temporary.cleanup)
        location = patch.object(collector,'HERE',Path(temporary.name))
        location.start()
        self.addCleanup(location.stop)
        (collector.HERE/'sources.json').write_text(json.dumps(
            dict(enabled=['freqtrade'], items_per_source=3)), encoding='utf8')

    def test_updates_versions_retries_and_restarts(self):
        source = 'freqtrade'
        encoded = json.dumps([RELEASE]).encode('utf8')
        modified = json.dumps([dict(RELEASE,name='Chronological signal testing')]).encode('utf8')
        client = Scripted(Response(encoded,source),Response(encoded,source),
                          Response(modified,source),URLError('offline'))
        with closing(collector.database()) as db:
            def run(limit):
                return collector.update_source(db,source,limit,opener=client,clock=lambda:START)
            self.assertEqual(run(2)['added'],1)
            self.assertEqual(run(2)['status'],'unchanged')
            self.assertEqual(client.requests[1].get_header('If-none-match'),'"etag-1"')
            self.assertEqual(run(3)['added'],1)
            self.assertIsNone(client.requests[2].get_header('If-none-match'))
            self.assertEqual(run(3)['status'],'error')
        with closing(collector.database()) as db:
            self.assertEqual(collector.integrity(db)['versioned_records'],2)
            self.assertEqual(collector.integrity(db)['bad_record_hashes'],[])
            hit=next(row for row in collector.documents(db,'Chronological testing') if row['source']==source)
            self.assertEqual(hit['published'],'2025-01-01')
            self.assertEqual(hit['authors'],'maintainer')
            self.assertEqual(hit['licence'],'GPL-3.0-only')
            self.assertEqual(hit['title'],'Chronological signal testing')
            self.assertFalse(any(row['source']==source for row in collector.documents(db,'Causal testing')))

    def test_304_and_rate_limit_are_non_destructive(self):
        source='freqtrade'
        url=collector.SOURCES[source][1]
        headers=Message()
        headers['Retry-After']='180'
        client=Scripted(Response(json.dumps([RELEASE]).encode(),source),
                        HTTPError(url,304,'unchanged',Message(),None),
                        HTTPError(url,429,'throttled',headers,None))
        with closing(collector.database()) as db:
            self.assertEqual(collector.update_source(db,source,3,opener=client,clock=lambda:START)['added'],1)
            self.assertEqual(collector.update_source(db,source,3,opener=client,clock=lambda:START)['status'],'unchanged')
            error=collector.update_source(db,source,3,opener=client,clock=lambda:START)
            self.assertEqual(error['retry_utc'],collector.timestamp(START+timedelta(seconds=180)))
            self.assertEqual(collector.update_source(db,source,3,opener=client,clock=lambda:START)['status'],'deferred')
            self.assertEqual(collector.integrity(db)['versioned_records'],1)

    def test_boundary_and_rdf(self):
        body=b'''<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
                xmlns="http://purl.org/rss/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">
                <channel/><item><title>Permitted study</title><link>/study</link>
                <dc:date>2026-07-31</dc:date><dc:creator>First Author</dc:creator><dc:creator>Second Author</dc:creator></item>
                <item><title>Reserved publication</title><link>/later</link><dc:date>2026-08-01</dc:date></item>
                </rdf:RDF>'''
        result=collector.parse_feed('bis',body,8)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['published'],'2026-07-31')
        self.assertEqual(result[0]['authors'],'First Author, Second Author')
        self.assertEqual(result[0]['evidence'],'external_reference_unverified')
        with self.assertRaises(ValueError):
            collector.parse_feed('bis',b'<!DOCTYPE rss><rss/>',8)

    def test_unapproved_source_and_oversized_response(self):
        with closing(collector.database()) as db:
            with self.assertRaises(ValueError):
                collector.update(db,'https://example.org/')
            source='freqtrade'
            client=Scripted(Response(b'x'*(collector.MAX_BYTES+1),source))
            result=collector.update_source(db,source,3,opener=client,clock=lambda:START)
            self.assertEqual(result['status'],'error')
            self.assertEqual(collector.integrity(db)['versioned_records'],0)


if __name__=='__main__':
    unittest.main()
