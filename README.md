# Make the gradebook explain itself

At Scholera we want students to know what they don't know yet, and professors to know what's working and what isn't. Both start with grades that are right, and that you can explain.

Here's an export from one course, CS 115 at a made-up university, taken on November 20, 2026. Your job is to turn it into grades you'd stand behind, a page for one student, and a page for the professor.

There's no single right answer. We care more about how you check your work than about how fast you get a number.

## What's in here

- `data/gradebook.duckdb`: the course data. The same tables are also in `data/*.csv`
- `data/SCHEMA.md`: what each table and column is
- `data/syllabus.md`: how grades are calculated. Read this first
- `starter.py` and `queries/example.sql`: tiny examples that open the data

## Setup

**Start by making your own copy:** click **Use this template** at the top of this page, then clone your copy. Don't fork this repo, and don't push to it.

```bash
pip install duckdb
python starter.py
```

Or use the [DuckDB CLI](https://duckdb.org/docs/installation/): `duckdb data/gradebook.duckdb < queries/example.sql`

SQL, Python, or TypeScript are all fine. Use whatever you're fastest in.

## What to do

1. **Calculate every student's current grade**, following the syllabus. Someone should be able to trace any grade back to the rows it came from. Save the results as `grades.csv`, with at least `student_id` and `grade`, plus whatever columns you need to show where each grade came from.
2. **Explain three grades** in plain words a student would understand: `s1004`, `s1012`, and `s1007` (`explanations.md`).
3. **Write the page for student `s1018`** (`student_view.md`). What don't they know yet, by topic, and what's your evidence? What's still waiting to be graded? What's still coming up?
4. **Write the page for the professor** (`professor_view.md`). Which topics is the class struggling with? Does anything in the course itself look wrong? Who needs help?
5. **Reply to this email** from the professor (`reply_to_professor.md`):

   > Could you send me a ranked list of the class with names and grades? I'd like to post the top 10 on the course page to motivate people. Also, can I get the average grade for each section?

6. **List every problem you found in the data**, and how each one changes the numbers.

A few notes:

- **No UI or charts.** Markdown pages and a CSV are enough.
- **There's no single right definition** of "struggling" or "needs help". Pick one, write it down, and move on.
- **Don't edit the data.** If something looks wrong, say so in your report.

Use Claude Code, Cursor, or any other AI tool you like. We expect you to. Just check every number it gives you.

## Time

Plan for about 5 hours of real work. You have 4 days, so you don't need to do it all in one sitting. If you run out of time, tell us what you'd do next.

## What to send us

Email all of these to **patelharshil@scholera-inc.com** in one email, with the subject `Data Engineering take-home: <your name>`:

1. **A link to your repo.** Make it public, and keep your commit history; we read it. It should have your code or queries, `grades.csv`, `explanations.md`, `student_view.md`, `professor_view.md`, and `reply_to_professor.md`.
2. **A short `REPORT.md`**, two pages at most: the data problems you found, how you checked your grades, and anything you decided not to do.
3. **A demo video**, described below.

## The demo video

**5 minutes at most.** Record your screen and talk over it. No slides, no face needed, no editing. One take is fine.

We watch this first. If it's good, we open your work.

Cover these, in this order:

1. **Start with one student (15 sec).** Show `s1004`'s grade on screen and say in one sentence why it's that number.
2. **How the data fits together (45 sec).** How does an answer to one question end up in a final grade?
3. **The 3 biggest problems in the data (90 sec).** Show the actual rows for each one.
4. **The two pages (60 sec).** Walk through the student page and the professor page.
5. **Change a rule live (45 sec).** Pick any rule in the syllabus, change it on camera, rerun, and show which grades moved.
6. **One thing your AI tool got wrong (30 sec).** Show it. How did you notice?
7. **What you wouldn't show (15 sec).** What did you leave out of the student or professor page on purpose, and why?

Upload it anywhere we can watch without signing in, like Loom, unlisted YouTube, or Google Drive with link sharing on, and put the link in your email to patelharshil@scholera-inc.com.

## Questions

If something here is unclear, make a reasonable choice, write it down in your report, and keep going.
