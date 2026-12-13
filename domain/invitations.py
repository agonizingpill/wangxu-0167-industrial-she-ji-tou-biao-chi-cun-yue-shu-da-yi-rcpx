"""标段阅图范围的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class InvitationsRecord:
    invite_id: str
    bidder: str
    tender: str
    annexes: list
    enabled: bool
    rev: int

    identity = 'invite_id'
    schema = """
CREATE TABLE IF NOT EXISTS "invitations" (
    "invite_id" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("invite_id")) > 0),
    "bidder" TEXT NOT NULL CHECK(length(trim("bidder")) > 0),
    "tender" TEXT NOT NULL CHECK(length(trim("tender")) > 0),
    "annexes" TEXT NOT NULL CHECK(json_valid("annexes") AND json_type("annexes") = 'array'),
    "enabled" INTEGER NOT NULL CHECK("enabled" IN (0, 1)),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "invitations_bidder" ON "invitations"("bidder", "invite_id");
CREATE INDEX IF NOT EXISTS "invitations_tender" ON "invitations"("tender", "invite_id");
"""

    def __post_init__(self):
        self.invite_id = check('invite_id', self.invite_id, str)
        self.bidder = check('bidder', self.bidder, str)
        self.tender = check('tender', self.tender, str)
        self.annexes = check('annexes', self.annexes, list)
        self.enabled = check('enabled', self.enabled, bool)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.invite_id, 'different_record')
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
            self.invite_id,
            self.bidder,
            self.tender,
            encode(self.annexes),
            self.enabled,
            self.rev,
        )
        db.execute('''
            INSERT INTO "invitations" ("invite_id", "bidder", "tender", "annexes", "enabled", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("invite_id") DO UPDATE SET
                "bidder" = excluded."bidder",
                "tender" = excluded."tender",
                "annexes" = excluded."annexes",
                "enabled" = excluded."enabled",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            invite_id=row['invite_id'],
            bidder=row['bidder'],
            tender=row['tender'],
            annexes=decode(row['annexes']),
            enabled=bool(row['enabled']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "invitations" WHERE "invite_id" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "invitations" ORDER BY "invite_id"')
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
        source = ' FROM "invitations" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "invite_id" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
