"""约束引证答复的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class ClarificationsRecord:
    letter: str
    proof: str
    bidder: str
    proposed_mm: int
    statement: str
    compliant: bool
    references: list
    rev: int

    identity = 'letter'
    schema = """
CREATE TABLE IF NOT EXISTS "clarifications" (
    "letter" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("letter")) > 0),
    "proof" TEXT NOT NULL CHECK(length(trim("proof")) > 0),
    "bidder" TEXT NOT NULL CHECK(length(trim("bidder")) > 0),
    "proposed_mm" INTEGER NOT NULL,
    "statement" TEXT NOT NULL CHECK(length(trim("statement")) > 0),
    "compliant" INTEGER NOT NULL CHECK("compliant" IN (0, 1)),
    "references" TEXT NOT NULL CHECK(json_valid("references") AND json_type("references") = 'array'),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "clarifications_proof" ON "clarifications"("proof", "letter");
CREATE INDEX IF NOT EXISTS "clarifications_bidder" ON "clarifications"("bidder", "letter");
"""

    def __post_init__(self):
        self.letter = check('letter', self.letter, str)
        self.proof = check('proof', self.proof, str)
        self.bidder = check('bidder', self.bidder, str)
        self.proposed_mm = check('proposed_mm', self.proposed_mm, int)
        self.statement = check('statement', self.statement, str)
        self.compliant = check('compliant', self.compliant, bool)
        self.references = check('references', self.references, list)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.letter, 'different_record')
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
            self.letter,
            self.proof,
            self.bidder,
            self.proposed_mm,
            self.statement,
            self.compliant,
            encode(self.references),
            self.rev,
        )
        db.execute('''
            INSERT INTO "clarifications" ("letter", "proof", "bidder", "proposed_mm", "statement", "compliant", "references", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("letter") DO UPDATE SET
                "proof" = excluded."proof",
                "bidder" = excluded."bidder",
                "proposed_mm" = excluded."proposed_mm",
                "statement" = excluded."statement",
                "compliant" = excluded."compliant",
                "references" = excluded."references",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            letter=row['letter'],
            proof=row['proof'],
            bidder=row['bidder'],
            proposed_mm=row['proposed_mm'],
            statement=row['statement'],
            compliant=bool(row['compliant']),
            references=decode(row['references']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "clarifications" WHERE "letter" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "clarifications" ORDER BY "letter"')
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
        source = ' FROM "clarifications" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "letter" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
