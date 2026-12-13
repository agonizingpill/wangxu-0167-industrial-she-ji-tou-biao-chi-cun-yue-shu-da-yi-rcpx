"""可见证据区间的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class IntersectionsRecord:
    proof: str
    question: str
    minimum: int
    maximum: int
    sources: dict
    feasible: bool
    rev: int

    identity = 'proof'
    schema = """
CREATE TABLE IF NOT EXISTS "intersections" (
    "proof" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("proof")) > 0),
    "question" TEXT NOT NULL CHECK(length(trim("question")) > 0),
    "minimum" INTEGER NOT NULL,
    "maximum" INTEGER NOT NULL,
    "sources" TEXT NOT NULL CHECK(json_valid("sources") AND json_type("sources") = 'object'),
    "feasible" INTEGER NOT NULL CHECK("feasible" IN (0, 1)),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "intersections_question" ON "intersections"("question", "proof");
"""

    def __post_init__(self):
        self.proof = check('proof', self.proof, str)
        self.question = check('question', self.question, str)
        self.minimum = check('minimum', self.minimum, int)
        self.maximum = check('maximum', self.maximum, int)
        self.sources = check('sources', self.sources, dict)
        self.feasible = check('feasible', self.feasible, bool)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.proof, 'different_record')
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
            self.proof,
            self.question,
            self.minimum,
            self.maximum,
            encode(self.sources),
            self.feasible,
            self.rev,
        )
        db.execute('''
            INSERT INTO "intersections" ("proof", "question", "minimum", "maximum", "sources", "feasible", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("proof") DO UPDATE SET
                "question" = excluded."question",
                "minimum" = excluded."minimum",
                "maximum" = excluded."maximum",
                "sources" = excluded."sources",
                "feasible" = excluded."feasible",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            proof=row['proof'],
            question=row['question'],
            minimum=row['minimum'],
            maximum=row['maximum'],
            sources=decode(row['sources']),
            feasible=bool(row['feasible']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "intersections" WHERE "proof" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "intersections" ORDER BY "proof"')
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
        source = ' FROM "intersections" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "proof" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
