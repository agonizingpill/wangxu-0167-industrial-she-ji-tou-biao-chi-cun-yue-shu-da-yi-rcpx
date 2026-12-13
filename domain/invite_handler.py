"""标段阅图范围。业务写入与关联状态变更共享一个事务。"""

from domain.invitations import InvitationsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'invitations'
COMMAND = 'invite'
TITLE = '标段阅图范围'
INPUTS = {
    'invite_id': 'str',
    'bidder': 'str',
    'tender': 'str',
    'annexes': 'list',
    'enabled': 'bool',
}
OUTPUTS = []


def apply(_u, body):
    shape(body, INPUTS)
    invite_id = check('invite_id', body['invite_id'], str)
    bidder = check('bidder', body['bidder'], str)
    tender = check('tender', body['tender'], str)
    annexes = check('annexes', body['annexes'], list)
    enabled = check('enabled', body['enabled'], bool)

    old = _u.one(TABLE, invite_id)
    require(annexes and len(set(annexes)) == len(annexes), 'bad_annex_set')
    if old:
        require(bidder == old['bidder'] and tender == old['tender'], 'invite_ownership')
    return _u.save(TABLE, {
        'invite_id': invite_id,
        'bidder': bidder,
        'tender': tender,
        'annexes': annexes,
        'enabled': enabled,
    })
