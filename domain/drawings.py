"""限值条款换版的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class DrawingsRecord:
    drawing: str
    tender: str
    annex: str
    dimension: str
    unit: str
    lower: int
    upper: int
    live: bool
    low_mm: int
    high_mm: int
    rev: int

    identity = 'drawing'
    schema = """
CREATE TABLE IF NOT EXISTS "drawings" (
    "drawing" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("drawing")) > 0),
    "tender" TEXT NOT NULL CHECK(length(trim("tender")) > 0),
    "annex" TEXT NOT NULL CHECK(length(trim("annex")) > 0),
    "dimension" TEXT NOT NULL CHECK(length(trim("dimension")) > 0),
    "unit" TEXT NOT NULL CHECK(length(trim("unit")) > 0),
    "lower" INTEGER NOT NULL,
    "upper" INTEGER NOT NULL,
    "live" INTEGER NOT NULL CHECK("live" IN (0, 1)),
    "low_mm" INTEGER NOT NULL,
    "high_mm" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "drawings_tender" ON "drawings"("tender", "drawing");
CREATE INDEX IF NOT EXISTS "drawings_annex" ON "drawings"("annex", "drawing");
CREATE INDEX IF NOT EXISTS "drawings_dimension" ON "drawings"("dimension", "drawing");
CREATE INDEX IF NOT EXISTS "drawings_unit" ON "drawings"("unit", "drawing");
"""

    def __post_init__(self):
        self.drawing = check('drawing', self.drawing, str)
        self.tender = check('tender', self.tender, str)
        self.annex = check('annex', self.annex, str)
        self.dimension = check('dimension', self.dimension, str)
        self.unit = check('unit', self.unit, str)
        self.lower = check('lower', self.lower, int)
        self.upper = check('upper', self.upper, int)
        self.live = check('live', self.live, bool)
        self.low_mm = check('low_mm', self.low_mm, int)
        self.high_mm = check('high_mm', self.high_mm, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.drawing, 'different_record')
            require(previous['rev'] + 1 == self.rev, 'revision_gap')
        else:
            require(self.rev == 1, 'no_predecessor')
        before = previous or {}
        changes = {}
        for field, value in self.as_record().items():
            if field in ('rev', self.identity):
                continue
            if field not in before or before[field] != value:
                changes[field] = {'from': before.get(field), 'to': value}
        return changes

    def write(self, db):
        parameters = (
            self.drawing,
            self.tender,
            self.annex,
            self.dimension,
            self.unit,
            self.lower,
            self.upper,
            self.live,
            self.low_mm,
            self.high_mm,
            self.rev,
        )
        db.execute('''
            INSERT INTO "drawings" ("drawing", "tender", "annex", "dimension", "unit", "lower", "upper", "live", "low_mm", "high_mm", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("drawing") DO UPDATE SET
                "tender" = excluded."tender",
                "annex" = excluded."annex",
                "dimension" = excluded."dimension",
                "unit" = excluded."unit",
                "lower" = excluded."lower",
                "upper" = excluded."upper",
                "live" = excluded."live",
                "low_mm" = excluded."low_mm",
                "high_mm" = excluded."high_mm",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            drawing=row['drawing'],
            tender=row['tender'],
            annex=row['annex'],
            dimension=row['dimension'],
            unit=row['unit'],
            lower=row['lower'],
            upper=row['upper'],
            live=bool(row['live']),
            low_mm=row['low_mm'],
            high_mm=row['high_mm'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "drawings" WHERE "drawing" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "drawings" ORDER BY "drawing"')
        return [cls.unpack(item) for item in cursor]

    @classmethod
    def select(cls, db, criteria, limit, offset):
        kinds = {column.name: column.type for column in fields(cls)}
        clauses = []
        parameters = []
        require(type(criteria) is dict, 'invalid_filter')
        for name, raw in criteria.items():
            require(name in kinds, 'unknown_filter', name)
            kind = kinds[name]
            value = check(name, raw, kind)
            if kind in (dict, list):
                value = encode(value)
            clauses.append(f'"{name}" = ?')
            parameters.append(value)
        condition = ' AND '.join(clauses) or '1'
        source = ' FROM "drawings" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "drawing" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
