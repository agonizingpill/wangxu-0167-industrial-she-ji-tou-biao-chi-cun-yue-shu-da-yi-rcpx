from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_ask_outcome(self):
        self.before(3)
        result = run(self.path, 'ask', {'question': 'Q', 'invite_id': 'G', 'bidder': '青叶', 'prompt': '柜宽限制是什么', 'follow': '-'})
        for column, expected in {'dimension': '柜宽'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'questions', 'Q'))

    def test_questions_filter(self):
        self.before(4)
        items = query(self.path, 'questions', criteria={'question': 'Q'})
        self.assertEqual(1, items['total'])
        self.assertEqual('Q', items['items'][0]['question'])

    def test_ask_idempotent_retry(self):
        self.before(3)
        body = {'question': 'Q', 'invite_id': 'G', 'bidder': '青叶', 'prompt': '柜宽限制是什么', 'follow': '-'}
        result = run(self.path, 'ask', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'ask', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_ask_stale_write(self):
        self.before(4)
        self.denied('ask', {'question': 'Q', 'invite_id': 'G', 'bidder': '青叶', 'prompt': '柜宽限制是什么', 'follow': '-'}, 'outdated', expected=0)

    def test_questions_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'questions', 'Q')
        versions = query(self.path, 'questions', 'Q', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_question(self):
        self.before(3)
        body = {'question': 'Q', 'invite_id': 'G', 'bidder': '青叶', 'prompt': '柜宽限制是什么', 'follow': '-'}
        del body['question']
        self.denied('ask', body, 'missing')

    def test_invitation_closed_after_3(self):
        self.before(3)
        self.denied('ask', {'question': 'Z', 'invite_id': 'G', 'bidder': '松木', 'prompt': '柜宽', 'follow': '-'}, 'invitation_closed')

    def test_clarify_dimension_after_3(self):
        self.before(3)
        self.denied('ask', {'question': 'Q', 'invite_id': 'G', 'bidder': '青叶', 'prompt': '高度', 'follow': '-'}, 'clarify_dimension')
