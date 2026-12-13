"""多轮尺寸意图。业务写入与关联状态变更共享一个事务。"""

from domain.questions import QuestionsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'questions'
COMMAND = 'ask'
TITLE = '多轮尺寸意图'
INPUTS = {
    'question': 'str',
    'invite_id': 'str',
    'bidder': 'str',
    'prompt': 'str',
    'follow': 'str',
}
OUTPUTS = ['dimension', 'permit_rev']


def apply(_u, body):
    shape(body, INPUTS)
    question = check('question', body['question'], str)
    invite_id = check('invite_id', body['invite_id'], str)
    bidder = check('bidder', body['bidder'], str)
    prompt = check('prompt', body['prompt'], str)
    follow = check('follow', body['follow'], str)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, question)
    permit = one('invitations', invite_id)
    require(permit and permit['enabled'] and (bidder == permit['bidder']), 'invitation_closed')
    require(not old, 'duplicate_question')
    require(question != '-', 'reserved_question')
    permit_rev = permit['rev']
    terms = {d['dimension'] for d in rows('drawings') if d['live'] and d['tender'] == permit['tender'] and (d['annex'] in permit['annexes']) and (d['dimension'] in prompt)}
    if follow != '-':
        earlier = one('questions', follow)
        require(earlier and earlier['invite_id'] == invite_id and (earlier['permit_rev'] == permit_rev), 'context_expired')
        if not terms:
            terms.add(earlier['dimension'])
    require(len(terms) == 1, 'clarify_dimension')
    dimension = next(iter(terms))
    return _u.save(TABLE, {
        'question': question,
        'invite_id': invite_id,
        'bidder': bidder,
        'prompt': prompt,
        'follow': follow,
        'dimension': dimension,
        'permit_rev': permit_rev,
    })
