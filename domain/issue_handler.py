"""限值条款换版。业务写入与关联状态变更共享一个事务。"""

from domain.drawings import DrawingsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'drawings'
COMMAND = 'issue'
TITLE = '限值条款换版'
INPUTS = {
    'drawing': 'str',
    'tender': 'str',
    'annex': 'str',
    'dimension': 'str',
    'unit': 'str',
    'lower': 'int',
    'upper': 'int',
    'live': 'bool',
}
OUTPUTS = ['low_mm', 'high_mm']


def apply(_u, body):
    shape(body, INPUTS)
    drawing = check('drawing', body['drawing'], str)
    tender = check('tender', body['tender'], str)
    annex = check('annex', body['annex'], str)
    dimension = check('dimension', body['dimension'], str)
    unit = check('unit', body['unit'], str)
    lower = check('lower', body['lower'], int)
    upper = check('upper', body['upper'], int)
    live = check('live', body['live'], bool)

    old = _u.one(TABLE, drawing)
    units = {'mm': 1, 'cm': 10, 'm': 1000}
    require(unit in units, 'unknown_unit')
    require(0 <= lower <= upper <= 100000, 'limits_reversed')
    require(not old or (tender, annex, dimension) == (old['tender'], old['annex'], old['dimension']), 'drawing_moved')
    low_mm, high_mm = (lower * units[unit], upper * units[unit])
    return _u.save(TABLE, {
        'drawing': drawing,
        'tender': tender,
        'annex': annex,
        'dimension': dimension,
        'unit': unit,
        'lower': lower,
        'upper': upper,
        'live': live,
        'low_mm': low_mm,
        'high_mm': high_mm,
    })
