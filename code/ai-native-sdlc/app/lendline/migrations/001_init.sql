CREATE TABLE members (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  card_number TEXT NOT NULL UNIQUE,
  joined_on TEXT NOT NULL
);
CREATE TABLE copies (
  id INTEGER PRIMARY KEY,
  work_id TEXT NOT NULL,              -- the title's id in the legacy catalogue
  status TEXT NOT NULL DEFAULT 'available'
    CHECK (status IN ('available', 'on_loan', 'on_hold_shelf', 'missing'))
);
CREATE TABLE loans (
  id INTEGER PRIMARY KEY,
  member_id INTEGER NOT NULL REFERENCES members(id),
  copy_id INTEGER NOT NULL REFERENCES copies(id),
  borrowed_at TEXT NOT NULL,
  due_on TEXT NOT NULL,
  returned_at TEXT
);
CREATE INDEX loans_by_member ON loans(member_id, returned_at);
CREATE TABLE holds (
  id INTEGER PRIMARY KEY,
  member_id INTEGER NOT NULL REFERENCES members(id),
  work_id TEXT NOT NULL,
  placed_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'waiting'
    CHECK (status IN ('waiting', 'ready', 'collected', 'cancelled', 'expired')),
  copy_id INTEGER REFERENCES copies(id),
  ready_on TEXT
);
CREATE INDEX holds_by_work ON holds(work_id, status, id);
CREATE TABLE fines (
  id INTEGER PRIMARY KEY,
  member_id INTEGER NOT NULL REFERENCES members(id),
  loan_id INTEGER REFERENCES loans(id),
  amount_cents INTEGER NOT NULL,
  paid_cents INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE TABLE outbox (
  id INTEGER PRIMARY KEY,
  member_id INTEGER NOT NULL REFERENCES members(id),
  kind TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY,
  staff_id TEXT NOT NULL,
  action TEXT NOT NULL,
  entity TEXT NOT NULL,
  entity_id INTEGER NOT NULL,
  reason TEXT,
  at TEXT NOT NULL
);
