from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_issue_outcome(self):
        self.before(1)
        result = run(self.path, 'issue', {'drawing': 'D1', 'tender': 'A', 'annex': '技术书', 'dimension': '柜宽', 'unit': 'cm', 'lower': 70, 'upper': 90, 'live': True})
        for column, expected in {'low_mm': 700}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'drawings', 'D1'))

    def test_drawings_filter(self):
        self.before(2)
        items = query(self.path, 'drawings', criteria={'drawing': 'D1'})
        self.assertEqual(1, items['total'])
        self.assertEqual('D1', items['items'][0]['drawing'])

    def test_issue_idempotent_retry(self):
        self.before(1)
        body = {'drawing': 'D1', 'tender': 'A', 'annex': '技术书', 'dimension': '柜宽', 'unit': 'cm', 'lower': 70, 'upper': 90, 'live': True}
        result = run(self.path, 'issue', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'issue', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_issue_stale_write(self):
        self.before(2)
        self.denied('issue', {'drawing': 'D1', 'tender': 'A', 'annex': '技术书', 'dimension': '柜宽', 'unit': 'cm', 'lower': 70, 'upper': 90, 'live': True}, 'outdated', expected=0)

    def test_drawings_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'drawings', 'D1')
        versions = query(self.path, 'drawings', 'D1', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_drawing(self):
        self.before(1)
        body = {'drawing': 'D1', 'tender': 'A', 'annex': '技术书', 'dimension': '柜宽', 'unit': 'cm', 'lower': 70, 'upper': 90, 'live': True}
        del body['drawing']
        self.denied('issue', body, 'missing')

    def test_drawing_moved_after_2(self):
        self.before(2)
        self.denied('issue', {'drawing': 'D1', 'tender': 'A', 'annex': '补图', 'dimension': '柜宽', 'unit': 'cm', 'lower': 70, 'upper': 85, 'live': True}, 'drawing_moved')
