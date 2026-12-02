
import duckdb
import pandas as pd
import math

# ==========================================
# 1. CONFIGURATION
# ==========================================

DB_PATH = "data/gradebook.duckdb"
EXPORT_CUTOFF = pd.Timestamp("2026-11-20 12:00:00")

CATEGORY_WEIGHTS = {
    "quiz": 30,
    "assignment": 40,
    "midterm": 30
}

con = duckdb.connect(DB_PATH, read_only=True)

print("Database connected successfully!")

# ==========================================
# 2. LOAD DATA
# ==========================================

students = con.execute("""
    SELECT student_id, name
    FROM students
""").fetchdf()

enrollments = con.execute("""
    SELECT student_id, section
    FROM enrollments
    WHERE status = 'active'
""").fetchdf()

assessments = con.execute("""
    SELECT *
    FROM assessments
    ORDER BY due_at
""").fetchdf()

questions = con.execute("""
    SELECT *
    FROM questions
""").fetchdf()

responses = con.execute("""
    SELECT
        r.response_id,
        r.student_id,
        r.question_id,
        r.answer,
        r.submitted_at,
        r.score,
        r.graded_at,
        q.assessment_id,
        q.points AS question_points
    FROM responses r
    JOIN questions q
        ON r.question_id = q.question_id
""").fetchdf()

assignment_submissions = con.execute("""
    SELECT *
    FROM assignment_submissions
""").fetchdf()

con.close()

print("Active students:", len(enrollments))
print("Assessments:", len(assessments))
print("Questions:", len(questions))
print("Responses:", len(responses))

# ==========================================
# 3. PREPARE TIMESTAMP COLUMNS
# ==========================================

for df, columns in [
    (assessments, ["due_at"]),
    (responses, ["submitted_at", "graded_at"]),
    (assignment_submissions, ["submitted_at", "graded_at"])
]:
    for column in columns:
        df[column] = pd.to_datetime(df[column])

# ==========================================
# 4. PREPARE LATEST RESPONSE HISTORY
# ==========================================

# Only submissions made by the export cutoff are considered.
responses = responses[
    responses["submitted_at"] <= EXPORT_CUTOFF
].copy()

# Grades entered after the cutoff were not available at export time.
responses["graded_at_asof"] = responses["graded_at"]

future_grades = (
    responses["graded_at_asof"].notna()
    & (responses["graded_at_asof"] > EXPORT_CUTOFF)
)

responses.loc[future_grades, "graded_at_asof"] = pd.NaT

responses["score_asof"] = responses["score"]

responses.loc[responses["graded_at_asof"].isna(), "score_asof"] = float("nan")

# Keep the latest graded version for each student-question.
responses = responses.sort_values(
    by=[
        "student_id",
        "question_id",
        "graded_at_asof",
        "response_id"
    ],
    ascending=[True, True, False, False],
    na_position="last"
)

latest_responses = responses.drop_duplicates(
    subset=["student_id", "question_id"],
    keep="first"
)

# ==========================================
# 5. PREPARE ASSIGNMENT SUBMISSIONS
# ==========================================

assignment_submissions = assignment_submissions[
    assignment_submissions["submitted_at"] <= EXPORT_CUTOFF
].copy()

# ==========================================
# 6. LATE PENALTY FUNCTION
# ==========================================

def calculate_late_penalty(submitted_at, due_at, points_possible):

    if pd.isna(submitted_at) or pd.isna(due_at):
        return 0, 0.0

    seconds_late = (submitted_at - due_at).total_seconds()

    if seconds_late <= 0:
        return 0, 0.0

    # Any part of a day counts as one full day.
    late_days = math.ceil(seconds_late / 86400)

    # Maximum penalty is 50% of possible points.
    penalty_days = min(late_days, 5)

    penalty_points = points_possible * 0.10 * penalty_days

    return late_days, penalty_points


# ==========================================
# 7. CALCULATE ONE ASSESSMENT ITEM
# ==========================================

def calculate_item(student_id, assessment):

    assessment_id = assessment["assessment_id"]
    category = assessment["category"]

    due_at = assessment["due_at"]
    points_possible = float(assessment["points_possible"])

    item = {
        "student_id": student_id,
        "assessment_id": assessment_id,
        "category": category,
        "due_at": due_at,
        "submitted_at": pd.NaT,
        "raw_score": 0.0,
        "penalty_points": 0.0,
        "earned_points": 0.0,
        "points_possible": points_possible,
        "late_days": 0,
        "status": "",
        "counted": False,
        "dropped": False
    }

    # --------------------------------------
    # QUIZ AND MIDTERM
    # --------------------------------------

    if category in ["quiz", "midterm"]:

        student_responses = latest_responses[
            (latest_responses["student_id"] == student_id)
            & (latest_responses["assessment_id"] == assessment_id)
        ].copy()

        expected_questions = questions[
            questions["assessment_id"] == assessment_id
        ]

        # No submission found.
        if student_responses.empty:

            if due_at <= EXPORT_CUTOFF:
                item["status"] = "missing_zero"
                item["counted"] = True

            else:
                item["status"] = "not_due"

            return item

        item["submitted_at"] = student_responses[
            "submitted_at"
        ].min()

        # Check if all questions have a response.
        expected_ids = set(expected_questions["question_id"])

        submitted_ids = set(student_responses["question_id"])

        missing_questions = expected_ids - submitted_ids

        # Any submitted question not yet graded?
        ungraded = (
            student_responses["score_asof"].isna().any()
            or student_responses["graded_at_asof"].isna().any()
        )

        if ungraded:
            item["status"] = "ungraded_excluded"
            return item

        # Missing question responses: conservatively exclude
        # rather than assume a score for absent records.
        if missing_questions:
            item["status"] = "incomplete_excluded"
            return item

        raw_score = float(student_responses["score_asof"].sum())

        late_days, penalty_points = calculate_late_penalty(
            item["submitted_at"],
            due_at,
            points_possible
        )

        earned_points = max(0.0, raw_score - penalty_points)

        item["raw_score"] = raw_score
        item["late_days"] = late_days
        item["penalty_points"] = penalty_points
        item["earned_points"] = earned_points
        item["status"] = "graded"
        item["counted"] = True

        return item

    # --------------------------------------
    # ASSIGNMENTS
    # --------------------------------------

    elif category == "assignment":

        submission = assignment_submissions[
            (assignment_submissions["student_id"] == student_id)
            & (assignment_submissions["assessment_id"] == assessment_id)
        ]

        if submission.empty:

            if due_at <= EXPORT_CUTOFF:
                item["status"] = "missing_zero"
                item["counted"] = True

            else:
                item["status"] = "not_due"

            return item

        submission = submission.iloc[0]

        item["submitted_at"] = submission["submitted_at"]

        # Submitted but not graded by export cutoff.
        if (
            pd.isna(submission["score"])
            or pd.isna(submission["graded_at"])
            or submission["graded_at"] > EXPORT_CUTOFF
        ):
            item["status"] = "ungraded_excluded"
            return item

        raw_score = float(submission["score"])

        late_days, penalty_points = calculate_late_penalty(
            submission["submitted_at"],
            due_at,
            points_possible
        )

        earned_points = max(0.0, raw_score - penalty_points)

        item["raw_score"] = raw_score
        item["late_days"] = late_days
        item["penalty_points"] = penalty_points
        item["earned_points"] = earned_points
        item["status"] = "graded"
        item["counted"] = True

        return item


# ==========================================
# 8. CALCULATE GRADES FOR ACTIVE STUDENTS
# ==========================================

all_student_results = []
all_item_details = []

for _, student in enrollments.iterrows():

    student_id = student["student_id"]
    section = student["section"]

    student_name = students.loc[
        students["student_id"] == student_id,
        "name"
    ].iloc[0]

    student_items = []

    # Calculate every assessment.
    for _, assessment in assessments.iterrows():

        item = calculate_item(student_id, assessment)

        student_items.append(item)

    # ======================================
    # 9. DROP LOWEST QUIZ
    # ======================================

    counted_quizzes = [
        item for item in student_items
        if item["category"] == "quiz"
        and item["counted"]
    ]

    dropped_quiz = None

    if len(counted_quizzes) >= 2:

        dropped_quiz = min(
            counted_quizzes,
            key=lambda item: (
                item["earned_points"] / item["points_possible"],
                item["assessment_id"]
            )
        )

        dropped_quiz["dropped"] = True

    # ======================================
    # 10. CATEGORY SCORES
    # ======================================

    category_results = {}

    for category in CATEGORY_WEIGHTS:

        category_items = [
            item for item in student_items
            if item["category"] == category
            and item["counted"]
            and not item["dropped"]
        ]

        earned = sum(
            item["earned_points"] for item in category_items
        )

        possible = sum(
            item["points_possible"] for item in category_items
        )

        if possible > 0:
            percentage = (earned / possible) * 100
        else:
            percentage = None

        category_results[category] = {
            "earned": earned,
            "possible": possible,
            "percentage": percentage
        }

    # ======================================
    # 11. WEIGHTED CURRENT GRADE
    # ======================================

    weighted_total = 0.0
    available_weight = 0

    for category, weight in CATEGORY_WEIGHTS.items():

        percentage = category_results[category]["percentage"]

        # Ignore categories with no counted items.
        if percentage is not None:

            weighted_total += percentage * weight
            available_weight += weight

    if available_weight > 0:
        final_grade = weighted_total / available_weight
    else:
        final_grade = None

    # ======================================
    # 12. STUDENT SUMMARY
    # ======================================

    result = {
        "student_id": student_id,
        "name": student_name,
        "section": section,
        "grade": round(final_grade, 2) if final_grade is not None else None
    }

    for category in CATEGORY_WEIGHTS:

        category_data = category_results[category]

        result[f"{category}_earned"] = round(
            category_data["earned"], 2
        )

        result[f"{category}_possible"] = round(
            category_data["possible"], 2
        )

        result[f"{category}_percentage"] = (
            round(category_data["percentage"], 2)
            if category_data["percentage"] is not None
            else None
        )

    result["dropped_quiz"] = (
        dropped_quiz["assessment_id"]
        if dropped_quiz is not None
        else None
    )

    # Add item-level details to grades.csv.
    for item in student_items:

        aid = item["assessment_id"]

        result[f"{aid}_status"] = item["status"]
        result[f"{aid}_raw_score"] = round(item["raw_score"], 2)
        result[f"{aid}_earned"] = round(item["earned_points"], 2)
        result[f"{aid}_possible"] = round(item["points_possible"], 2)
        result[f"{aid}_penalty"] = round(item["penalty_points"], 2)
        result[f"{aid}_late_days"] = item["late_days"]
        result[f"{aid}_dropped"] = item["dropped"]

        detail = item.copy()
        detail["name"] = student_name
        detail["section"] = section

        all_item_details.append(detail)

    all_student_results.append(result)


# ==========================================
# 13. CREATE OUTPUT FILES
# ==========================================

grades_df = pd.DataFrame(all_student_results)

details_df = pd.DataFrame(all_item_details)

grades_df = grades_df.sort_values("student_id")

grades_df.to_csv("grades.csv", index=False)

details_df.to_csv("grade_details.csv", index=False)


# ==========================================
# 14. VALIDATION SUMMARY
# ==========================================

print("\n========== GRADE CALCULATION COMPLETE ==========")

print("Students calculated:", len(grades_df))

print("Students with grades:", grades_df["grade"].notna().sum())

print("Students without grades:", grades_df["grade"].isna().sum())

print("\n========== CATEGORY AVERAGES ==========")

for category in CATEGORY_WEIGHTS:

    column = f"{category}_percentage"

    print(
        category.title(),
        ":",
        round(grades_df[column].mean(), 2)
        if grades_df[column].notna().any()
        else "No counted items"
    )

print("\n========== ITEM STATUS SUMMARY ==========")

print(
    details_df.groupby(
        ["category", "status"]
    ).size().to_string()
)

print("\n========== SECTION STUDENT COUNTS ==========")

print(
    grades_df.groupby("section")["student_id"]
    .count()
    .to_string()
)

print("\nFiles created successfully:")
print("1. grades.csv")
print("2. grade_details.csv")

# ==========================================
# 15. FINAL GRADE VALIDATION
# ==========================================

print("\n========== FINAL GRADE VALIDATION ==========")

# Check duplicate students
print(
    "Duplicate students:",
    grades_df["student_id"].duplicated().sum()
)

# Check missing grades
print(
    "Missing grades:",
    grades_df["grade"].isna().sum()
)

# Check grade range
print(
    "Minimum grade:",
    grades_df["grade"].min()
)

print(
    "Maximum grade:",
    grades_df["grade"].max()
)

# Check invalid item scores
print(
    "Negative earned points:",
    (details_df["earned_points"] < 0).sum()
)

print(
    "Earned points above possible:",
    (details_df["earned_points"] > details_df["points_possible"]).sum()
)

# Check excessive penalties
print(
    "Penalties above 50%:",
    (
        details_df["penalty_points"]
        > details_df["points_possible"] * 0.5
    ).sum()
)

# Check dropped quizzes
print("\nDropped quiz count per student:")

print(
    details_df[details_df["dropped"]]
    .groupby("student_id")
    .size()
    .value_counts()
    .sort_index()
)

# Check missing and not-due items
print("\nMissing work items:", 
      (details_df["status"] == "missing_zero").sum())

print("Not-due items:",
      (details_df["status"] == "not_due").sum())

print("\n========== TOP 10 STUDENTS ==========")

print(
    grades_df[
        ["student_id", "name", "section", "grade"]
    ]
    .sort_values("grade", ascending=False)
    .head(10)
    .to_string(index=False)
)

print("\n========== REQUIRED STUDENT GRADE DETAILS ==========")

target_ids = ["s1004", "s1012", "s1007"]

print("\nFINAL GRADES:")

print(
    grades_df[
        grades_df["student_id"].isin(target_ids)
    ][
        ["student_id", "name", "section",
         "quiz_percentage", "assignment_percentage",
         "midterm_percentage", "dropped_quiz", "grade"]
    ].to_string(index=False)
)

print("\nASSESSMENT BREAKDOWN:")

print(
    details_df[
        details_df["student_id"].isin(target_ids)
    ][
        ["student_id", "assessment_id", "status",
         "raw_score", "penalty_points",
         "earned_points", "points_possible", "dropped"]
    ].sort_values(
        ["student_id", "assessment_id"]
    ).to_string(index=False)
)