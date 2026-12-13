from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_invite_outcome(self):
        self.before(0)
        result = run(self.path, 'invite', {'invite_id': 'G', 'bidder': '青叶', 'tender': 'A', 'annexes': ['技术书', '补图'], 'enabled': True})
        for column, expected in {'enabled': True}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'invitations', 'G'))

    def test_invitations_filter(self):
        self.before(1)
        items = query(self.path, 'invitations', criteria={'invite_id': 'G'})
        self.assertEqual(1, items['total'])
        self.assertEqual('G', items['items'][0]['invite_id'])

    def test_invite_idempotent_retry(self):
        self.before(0)
        body = {'invite_id': 'G', 'bidder': '青叶', 'tender': 'A', 'annexes': ['技术书', '补图'], 'enabled': True}
        result = run(self.path, 'invite', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'invite', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_invite_stale_write(self):
        self.before(1)
        self.denied('invite', {'invite_id': 'G', 'bidder': '青叶', 'tender': 'A', 'annexes': ['技术书', '补图'], 'enabled': True}, 'outdated', expected=0)

    def test_invitations_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'invitations', 'G')
        versions = query(self.path, 'invitations', 'G', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_invite_id(self):
        self.before(0)
        body = {'invite_id': 'G', 'bidder': '青叶', 'tender': 'A', 'annexes': ['技术书', '补图'], 'enabled': True}
        del body['invite_id']
        self.denied('invite', body, 'missing')

    def test_invite_ownership_after_1(self):
        self.before(1)
        self.denied('invite', {'invite_id': 'G', 'bidder': '红叶', 'tender': 'A', 'annexes': ['技术书'], 'enabled': True}, 'invite_ownership')
