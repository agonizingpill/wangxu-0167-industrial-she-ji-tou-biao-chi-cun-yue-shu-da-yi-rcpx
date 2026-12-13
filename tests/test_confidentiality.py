from tests import StoreCase
from runtime.routes import route
from runtime.security import login
from runtime.validation import Problem


class ArchiveBoundaries(StoreCase):
    def test_operators_have_no_archive_access(self):
        self.before(len(self.flow))
        for path in ['/records/drawings', '/history/clarifications', '/changes']:
            for role in ('viewer', 'operator'):
                headers = {'Authorization': 'Bearer ' + login(role, role + '-demo')}
                with self.assertRaises(Problem) as denied:
                    route(self.path, 'GET', path, headers, {})
                self.assertEqual(403, denied.exception.status)

    def test_archive_for_internal_review(self):
        self.before(len(self.flow))
        auth = {'Authorization': 'Bearer ' + login('admin', 'admin-demo')}
        result = route(self.path, 'GET', '/records/drawings', auth, {})
        self.assertGreater(result['total'], 0)
