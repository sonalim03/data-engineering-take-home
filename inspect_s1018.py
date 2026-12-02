
import duckdb
import pandas as pd

con = duckdb.connect("data/gradebook.duckdb", read_only=True)
cutoff = pd.Timestamp("2026-11-20 12:00:00")

print("\n========== STUDENT s1018 ==========")
print(con.execute("""
    SELECT s.student_id, s.name, e.section, e.status
    FROM students s
    JOIN enrollments e ON s.student_id = e.student_id
    WHERE s.student_id = 's1018'
""").df().to_string(index=False))

# Latest response version available at the cutoff
responses = con.execute("""
    SELECT *
    FROM (
        SELECT
            r.student_id,
            r.question_id,
            r.response_id,
            r.submitted_at,
            r.score,
            r.graded_at,
            q.assessment_id,
            q.topic,
            q.points AS question_points,
            a.title,
            a.category,
            a.due_at,
            ROW_NUMBER() OVER (
                PARTITION BY r.student_id, r.question_id
                ORDER BY
                    CASE WHEN r.graded_at IS NULL THEN 1 ELSE 0 END,
                    r.graded_at DESC,
                    r.response_id DESC
            ) AS rn
        FROM responses r
        JOIN questions q ON r.question_id = q.question_id
        JOIN assessments a ON q.assessment_id = a.assessment_id
        WHERE r.student_id = 's1018'
          AND r.submitted_at <= TIMESTAMP '2026-11-20 12:00:00'
    )
    WHERE rn = 1
""").df()

responses["graded_as_of_cutoff"] = (
    responses["graded_at"].notna()
    & (pd.to_datetime(responses["graded_at"]) <= cutoff)
)

responses["score_as_of_cutoff"] = responses["score"].where(
    responses["graded_as_of_cutoff"]
)

print("\n========== QUIZ / MIDTERM STATUS ==========")

for assessment_id, group in responses.groupby("assessment_id"):
    total_questions = con.execute("""
        SELECT COUNT(*) FROM questions
        WHERE assessment_id = ?
    """, [assessment_id]).fetchone()[0]

    graded_count = int(group["graded_as_of_cutoff"].sum())

    print(
        assessment_id,
        "|", group["title"].iloc[0],
        "| Responses:", len(group), "/", total_questions,
        "| Graded:", graded_count,
        "| Status:",
        "graded" if len(group) == total_questions
        and graded_count == total_questions else "incomplete/ungraded"
    )

print("\n========== TOPIC-WISE PERFORMANCE ==========")

# Only include assessments with all questions graded
valid_assessments = []

for assessment_id, group in responses.groupby("assessment_id"):
    total_questions = con.execute("""
        SELECT COUNT(*) FROM questions
        WHERE assessment_id = ?
    """, [assessment_id]).fetchone()[0]

    if len(group) == total_questions and group["graded_as_of_cutoff"].all():
        valid_assessments.append(assessment_id)

topic_data = responses[
    responses["assessment_id"].isin(valid_assessments)
].copy()

if not topic_data.empty:
    topic_summary = topic_data.groupby("topic").agg(
        earned=("score_as_of_cutoff", "sum"),
        possible=("question_points", "sum"),
        questions=("question_id", "count")
    ).reset_index()

    topic_summary["percentage"] = (
        topic_summary["earned"] / topic_summary["possible"] * 100
    ).round(2)

    print(topic_summary.sort_values("percentage").to_string(index=False))
else:
    print("No fully graded quiz/midterm assessments available.")

print("\n========== QUESTION-LEVEL EVIDENCE ==========")
print(
    responses[
        ["assessment_id", "question_id", "topic",
         "score_as_of_cutoff", "question_points",
         "graded_as_of_cutoff"]
    ].to_string(index=False)
)

print("\n========== ASSIGNMENT STATUS ==========")

assignments = con.execute("""
    SELECT
        a.assessment_id,
        a.title,
        a.due_at,
        a.points_possible,
        sub.submitted_at,
        sub.score,
        sub.graded_at
    FROM assessments a
    LEFT JOIN assignment_submissions sub
      ON a.assessment_id = sub.assessment_id
     AND sub.student_id = 's1018'
     AND sub.submitted_at <= TIMESTAMP '2026-11-20 12:00:00'
    WHERE LOWER(a.category) = 'assignment'
    ORDER BY a.due_at
""").df()

print(assignments.to_string(index=False))

print("\n========== UPCOMING ASSESSMENTS ==========")

upcoming = con.execute("""
    SELECT assessment_id, title, category, due_at, points_possible
    FROM assessments
    WHERE due_at > TIMESTAMP '2026-11-20 12:00:00'
    ORDER BY due_at
""").df()

print(upcoming.to_string(index=False))

con.close()
