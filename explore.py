import duckdb

con = duckdb.connect("data/gradebook.duckdb", read_only=True)

print("\n========== ACTIVE STUDENTS BY SECTION ==========")

result = con.execute("""
    SELECT
        section,
        COUNT(*) AS active_students
    FROM enrollments
    WHERE status = 'active'
    GROUP BY section
    ORDER BY section
""").fetchdf()

print(result.to_string(index=False))

con.close()