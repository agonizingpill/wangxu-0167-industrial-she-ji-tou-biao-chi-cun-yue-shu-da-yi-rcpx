from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_intersect_outcome(self):
        self.before(4)
        result = run(self.path, 'intersect', {'proof': 'P', 'question': 'Q'})
        for column, expected in {'minimum': 750, 'maximum': 900}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'intersections', 'P'))

    def test_intersections_filter(self):
        self.before(5)
        items = query(self.path, 'intersections', criteria={'proof': 'P'})
        self.assertEqual(1, items['total'])
        self.assertEqual('P', items['items'][0]['proof'])

    def test_intersect_idempotent_retry(self):
        self.before(4)
        body = {'proof': 'P', 'question': 'Q'}
        result = run(self.path, 'intersect', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'intersect', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_intersect_stale_write(self):
        self.before(5)
        self.denied('intersect', {'proof': 'P', 'question': 'Q'}, 'outdated', expected=0)

    def test_intersections_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'intersections', 'P')
        versions = query(self.path, 'intersections', 'P', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_proof(self):
        self.before(4)
        body = {'proof': 'P', 'question': 'Q'}
        del body['proof']
        self.denied('intersect', body, 'missing')

    def test_proof_reassigned_after_7(self):
        self.before(7)
        self.denied('intersect', {'proof': 'P', 'question': 'Q2'}, 'proof_reassigned')

    def test_permission_changed_after_12(self):
        self.before(12)
        self.denied('intersect', {'proof': 'P3', 'question': 'Q2'}, 'permission_changed')
