-- Run with: duckdb data/gradebook.duckdb < queries/example.sql
SELECT assessment_id, title, category, due_at, points_possible
FROM assessments
ORDER BY due_at;
