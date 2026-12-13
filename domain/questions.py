"""多轮尺寸意图的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class QuestionsRecord:
    question: str
    invite_id: str
    bidder: str
    prompt: str
    follow: str
    dimension: str
    permit_rev: int
    rev: int

    identity = 'question'
    schema = """
CREATE TABLE IF NOT EXISTS "questions" (
    "question" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("question")) > 0),
    "invite_id" TEXT NOT NULL CHECK(length(trim("invite_id")) > 0),
    "bidder" TEXT NOT NULL CHECK(length(trim("bidder")) > 0),
    "prompt" TEXT NOT NULL CHECK(length(trim("prompt")) > 0),
    "follow" TEXT NOT NULL CHECK(length(trim("follow")) > 0),
    "dimension" TEXT NOT NULL CHECK(length(trim("dimension")) > 0),
    "permit_rev" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "questions_invite_id" ON "questions"("invite_id", "question");
CREATE INDEX IF NOT EXISTS "questions_bidder" ON "questions"("bidder", "question");
CREATE INDEX IF NOT EXISTS "questions_prompt" ON "questions"("prompt", "question");
CREATE INDEX IF NOT EXISTS "questions_follow" ON "questions"("follow", "question");
"""

    def __post_init__(self):
        self.question = check('question', self.question, str)
        self.invite_id = check('invite_id', self.invite_id, str)
        self.bidder = check('bidder', self.bidder, str)
        self.prompt = check('prompt', self.prompt, str)
        self.follow = check('follow', self.follow, str)
        self.dimension = check('dimension', self.dimension, str)
        self.permit_rev = check('permit_rev', self.permit_rev, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.question, 'different_record')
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
            self.question,
            self.invite_id,
            self.bidder,
            self.prompt,
            self.follow,
            self.dimension,
            self.permit_rev,
            self.rev,
        )
        db.execute('''
            INSERT INTO "questions" ("question", "invite_id", "bidder", "prompt", "follow", "dimension", "permit_rev", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("question") DO UPDATE SET
                "invite_id" = excluded."invite_id",
                "bidder" = excluded."bidder",
                "prompt" = excluded."prompt",
                "follow" = excluded."follow",
                "dimension" = excluded."dimension",
                "permit_rev" = excluded."permit_rev",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            question=row['question'],
            invite_id=row['invite_id'],
            bidder=row['bidder'],
            prompt=row['prompt'],
            follow=row['follow'],
            dimension=row['dimension'],
            permit_rev=row['permit_rev'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "questions" WHERE "question" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "questions" ORDER BY "question"')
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
        source = ' FROM "questions" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "question" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
