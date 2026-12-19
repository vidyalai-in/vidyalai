CREATE INDEX outbox_by_member ON outbox(member_id, kind, created_at);
CREATE INDEX loans_by_due ON loans(returned_at, due_on);
CREATE INDEX holds_by_member ON holds(member_id, status);
