from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_reply_outcome(self):
        self.before(5)
        result = run(self.path, 'reply', {'letter': 'L', 'proof': 'P', 'bidder': '青叶', 'proposed_mm': 900})
        for column, expected in {'statement': '柜宽允许 750–900 mm', 'compliant': True}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'clarifications', 'L'))

    def test_clarifications_filter(self):
        self.before(6)
        items = query(self.path, 'clarifications', criteria={'letter': 'L'})
        self.assertEqual(1, items['total'])
        self.assertEqual('L', items['items'][0]['letter'])

    def test_reply_idempotent_retry(self):
        self.before(5)
        body = {'letter': 'L', 'proof': 'P', 'bidder': '青叶', 'proposed_mm': 900}
        result = run(self.path, 'reply', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'reply', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_reply_stale_write(self):
        self.before(6)
        self.denied('reply', {'letter': 'L', 'proof': 'P', 'bidder': '青叶', 'proposed_mm': 900}, 'outdated', expected=0)

    def test_clarifications_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'clarifications', 'L')
        versions = query(self.path, 'clarifications', 'L', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_letter(self):
        self.before(5)
        body = {'letter': 'L', 'proof': 'P', 'bidder': '青叶', 'proposed_mm': 900}
        del body['letter']
        self.denied('reply', body, 'missing')

    def test_permission_changed_after_5(self):
        self.before(5)
        self.denied('reply', {'letter': 'L', 'proof': 'P', 'bidder': '湖光', 'proposed_mm': 780}, 'permission_changed')

    def test_redraw_required_after_8(self):
        self.before(8)
        self.denied('reply', {'letter': 'L2', 'proof': 'P', 'bidder': '青叶', 'proposed_mm': 900}, 'redraw_required')

    def test_contradictory_constraints_after_10(self):
        self.before(10)
        self.denied('reply', {'letter': 'L3', 'proof': 'P2', 'bidder': '青叶', 'proposed_mm': 910}, 'contradictory_constraints')
