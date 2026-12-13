"""可见证据区间。业务写入与关联状态变更共享一个事务。"""

from domain.intersections import IntersectionsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'intersections'
COMMAND = 'intersect'
TITLE = '可见证据区间'
INPUTS = {
    'proof': 'str',
    'question': 'str',
}
OUTPUTS = ['minimum', 'maximum', 'sources', 'feasible']


def apply(_u, body):
    shape(body, INPUTS)
    proof = check('proof', body['proof'], str)
    question = check('question', body['question'], str)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, proof)
    if old:
        require(old['question'] == question, 'proof_reassigned')
    request = one('questions', question)
    require(request, 'question_missing')
    permit = one('invitations', request['invite_id'])
    require(permit['enabled'] and permit['rev'] == request['permit_rev'], 'permission_changed')
    limits = []
    for doc in rows('drawings'):
        if not doc['live'] or doc['tender'] != permit['tender']:
            continue
        if doc['annex'] in permit['annexes'] and doc['dimension'] == request['dimension']:
            limits.append(doc)
    require(limits, 'no_authorized_limits')
    minimum = max((d['low_mm'] for d in limits))
    maximum = min((d['high_mm'] for d in limits))
    sources = {d['drawing']: d['rev'] for d in limits}
    feasible = minimum <= maximum
    return _u.save(TABLE, {
        'proof': proof,
        'question': question,
        'minimum': minimum,
        'maximum': maximum,
        'sources': sources,
        'feasible': feasible,
    })
