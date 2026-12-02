# Tables

The same data is in `gradebook.duckdb` and in the CSV files. Use whichever you like.

**students**: one row per account.
`student_id`, `name`, `email`

**enrollments**: who is in the course.
`student_id`, `course_id`, `section` (A, B, or C), `status` (active or dropped), `enrolled_at`, `dropped_at`

**assessments**: every quiz, assignment, and the midterm.
`assessment_id`, `title`, `category` (quiz, assignment, midterm), `due_at`, `points_possible`

**questions**: questions on quizzes and the midterm. Assignments are graded as a whole and have no questions.
`question_id`, `assessment_id`, `number`, `topic`, `kind` (multiple_choice or written), `points`, `answer_key` (multiple choice only)

**responses**: answers to quiz and midterm questions.
`response_id`, `student_id`, `question_id`, `answer`, `submitted_at`, `score`, `graded_at`
All answers from one sitting share the same `submitted_at`. `score` and `graded_at` are empty until graded.

**assignment_submissions**: assignment submissions.
`submission_id`, `student_id`, `assessment_id`, `submitted_at`, `score`, `graded_at`
`score` and `graded_at` are empty until graded.

**regrades**: a log of regrades.
`regrade_id`, `student_id`, `question_id`, `old_score`, `new_score`, `requested_at`, `regraded_at`, `reason`

All times are UTC.
