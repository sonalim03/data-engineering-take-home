
import duckdb
import pandas as pd

con = duckdb.connect("data/gradebook.duckdb", read_only=True)
cutoff = pd.Timestamp("2026-11-20 12:00:00")

# Active students
students = con.execute("""
    SELECT s.student_id, s.name, e.section
    FROM students s
    JOIN enrollments e ON s.student_id = e.student_id
    WHERE e.status = 'active'
""").df()

print("\n========== CLASS OVERVIEW ==========")
print("Active students:", len(students))
print(students.groupby("section").size().to_string())

# Latest response available as of cutoff
responses = con.execute("""
    SELECT *
    FROM (
        SELECT
            r.student_id,
            r.question_id,
            r.response_id,
            r.score,
            r.graded_at,
            q.assessment_id,
            q.topic,
            q.points AS possible,
            a.category,
            ROW_NUMBER() OVER (
                PARTITION BY r.student_id, r.question_id
                ORDER BY
                    CASE
                        WHEN r.graded_at IS NULL
                          OR r.graded_at > TIMESTAMP '2026-11-20 12:00:00'
                        THEN 1 ELSE 0
                    END,
                    r.graded_at DESC,
                    r.response_id DESC
            ) AS rn
        FROM responses r
        JOIN questions q ON r.question_id = q.question_id
        JOIN assessments a ON q.assessment_id = a.assessment_id
        JOIN enrollments e ON r.student_id = e.student_id
        WHERE e.status = 'active'
          AND r.submitted_at <= TIMESTAMP '2026-11-20 12:00:00'
          AND LOWER(a.category) IN ('quiz', 'midterm')
    )
    WHERE rn = 1
""").df()

responses["graded_asof"] = (
    responses["graded_at"].notna()
    & (pd.to_datetime(responses["graded_at"]) <= cutoff)
)

responses["score_asof"] = responses["score"].where(
    responses["graded_asof"]
)

# Exclude the entire quiz/midterm item for a student
# if any question is missing or ungraded.
valid_items = []

for (student_id, assessment_id), group in responses.groupby(
    ["student_id", "assessment_id"]
):
    total_questions = con.execute("""
        SELECT COUNT(*)
        FROM questions
        WHERE assessment_id = ?
    """, [assessment_id]).fetchone()[0]

    if (
        len(group) == total_questions
        and group["graded_asof"].all()
    ):
        valid_items.append((student_id, assessment_id))

responses["valid_item"] = responses.apply(
    lambda row: (
        row["student_id"], row["assessment_id"]
    ) in valid_items,
    axis=1
)

valid_responses = responses[responses["valid_item"]].copy()

print("\n========== CLASS TOPIC PERFORMANCE ==========")

topic_summary = valid_responses.groupby("topic").agg(
    earned=("score_asof", "sum"),
    possible=("possible", "sum"),
    response_count=("question_id", "count")
).reset_index()

topic_summary["percentage"] = (
    topic_summary["earned"] / topic_summary["possible"] * 100
).round(2)

print(
    topic_summary.sort_values("percentage").to_string(index=False)
)

print("\n========== STUDENTS WITH LOW TOPIC SCORES ==========")

student_topic = valid_responses.groupby(
    ["student_id", "topic"]
).agg(
    earned=("score_asof", "sum"),
    possible=("possible", "sum")
).reset_index()

student_topic["percentage"] = (
    student_topic["earned"] / student_topic["possible"] * 100
).round(2)

weak_topics = student_topic[
    student_topic["percentage"] < 40
].merge(students, on="student_id")

print(
    weak_topics[
        ["student_id", "name", "section", "topic", "percentage"]
    ].sort_values(["topic", "percentage"]).to_string(index=False)
)

print("\n========== UNGRADED ASSIGNMENTS ==========")

assignments = con.execute("""
    SELECT
        a.assessment_id,
        a.title,
        COUNT(DISTINCT sub.student_id) AS submitted,
        COUNT(DISTINCT CASE
            WHEN sub.score IS NULL
              OR sub.graded_at IS NULL
              OR sub.graded_at > TIMESTAMP '2026-11-20 12:00:00'
            THEN sub.student_id
        END) AS ungraded
    FROM assessments a
    LEFT JOIN assignment_submissions sub
      ON a.assessment_id = sub.assessment_id
     AND sub.submitted_at <= TIMESTAMP '2026-11-20 12:00:00'
    WHERE LOWER(a.category) = 'assignment'
    GROUP BY a.assessment_id, a.title, a.due_at
    ORDER BY a.due_at
""").df()

print(assignments.to_string(index=False))

print("\n========== STUDENTS NEEDING GRADE SUPPORT ==========")

grades = pd.read_csv("grades.csv")

print("Class average:", round(grades["grade"].mean(), 2))
print("Students below 70:", (grades["grade"] < 70).sum())

print(
    grades[grades["grade"] < 70][
        ["student_id", "name", "section", "grade"]
    ].sort_values("grade").to_string(index=False)
)

print("\n========== SECTION AVERAGES ==========")

print(
    grades.groupby("section")["grade"]
    .agg(["count", "mean"])
    .round(2).to_string()
)

print("\n========== LOWEST 10 GRADES ==========")

print(
    grades.sort_values("grade")[
        ["student_id", "name", "section", "grade"]
    ].head(10).to_string(index=False)
)

con.close()
