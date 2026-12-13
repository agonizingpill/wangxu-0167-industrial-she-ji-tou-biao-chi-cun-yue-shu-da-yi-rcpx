"""约束引证答复。业务写入与关联状态变更共享一个事务。"""

from domain.clarifications import ClarificationsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'clarifications'
COMMAND = 'reply'
TITLE = '约束引证答复'
INPUTS = {
    'letter': 'str',
    'proof': 'str',
    'bidder': 'str',
    'proposed_mm': 'int',
}
OUTPUTS = ['statement', 'compliant', 'references']


def apply(_u, body):
    shape(body, INPUTS)
    letter = check('letter', body['letter'], str)
    proof = check('proof', body['proof'], str)
    bidder = check('bidder', body['bidder'], str)
    proposed_mm = check('proposed_mm', body['proposed_mm'], int)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, letter)
    if old:
        require(old['proof'] == proof and old['bidder'] == bidder, 'reply_reassigned')
    found = one('intersections', proof)
    require(found and found['feasible'], 'contradictory_constraints')
    request = one('questions', found['question'])
    permit = one('invitations', request['invite_id'])
    require(permit['enabled'] and permit['bidder'] == bidder and (permit['rev'] == request['permit_rev']), 'permission_changed')
    current = {d['drawing']: d['rev'] for d in rows('drawings') if d['live'] and d['tender'] == permit['tender'] and (d['annex'] in permit['annexes']) and (d['dimension'] == request['dimension'])}
    require(current == found['sources'], 'redraw_required')
    require(proposed_mm >= 0, 'negative_dimension')
    compliant = found['minimum'] <= proposed_mm <= found['maximum']
    references = [k + '@' + str(v) for k, v in sorted(current.items())]
    statement = request['dimension'] + '允许 ' + str(found['minimum']) + '–' + str(found['maximum']) + ' mm'
    return _u.save(TABLE, {
        'letter': letter,
        'proof': proof,
        'bidder': bidder,
        'proposed_mm': proposed_mm,
        'statement': statement,
        'compliant': compliant,
        'references': references,
    })
