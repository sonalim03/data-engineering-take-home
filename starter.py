import duckdb

# Opens the course data. Run: python starter.py
con = duckdb.connect("data/gradebook.duckdb", read_only=True)
print(con.execute("SELECT assessment_id, title, category, due_at FROM assessments ORDER BY due_at").fetchall())
