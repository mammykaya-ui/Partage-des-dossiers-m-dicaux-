import sqlite3

conn = sqlite3.connect("database/medical_platform.db")

cols = [row[1] for row in conn.execute("PRAGMA table_info(access_logs)")]
if "facility_id" not in cols:
    conn.execute("ALTER TABLE access_logs ADD COLUMN facility_id INTEGER")
    conn.execute(
        "UPDATE access_logs SET facility_id = (SELECT health_facility_id FROM users WHERE users.id = access_logs.user_id) WHERE facility_id IS NULL"
    )

cols2 = [row[1] for row in conn.execute("PRAGMA table_info(share_requests)")]
for col, sql in {
    "requested_by_id": "ALTER TABLE share_requests ADD COLUMN requested_by_id INTEGER",
    "approved_by_id": "ALTER TABLE share_requests ADD COLUMN approved_by_id INTEGER",
    "expires_at": "ALTER TABLE share_requests ADD COLUMN expires_at DATETIME",
}.items():
    if col not in cols2:
        conn.execute(sql)

conn.execute("UPDATE share_requests SET requested_by_id = from_user_id WHERE requested_by_id IS NULL")
conn.execute("UPDATE share_requests SET expires_at = datetime(created_at, '+7 days') WHERE expires_at IS NULL")
conn.execute("CREATE INDEX IF NOT EXISTS ix_access_logs_facility_id ON access_logs (facility_id)")
conn.execute("CREATE INDEX IF NOT EXISTS ix_share_requests_requested_by_id ON share_requests (requested_by_id)")
conn.execute("CREATE INDEX IF NOT EXISTS ix_share_requests_approved_by_id ON share_requests (approved_by_id)")
conn.commit()
conn.close()
print("access log columns added")
