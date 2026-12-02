# Data Engineering Take-Home Report

**Course:** CS 115 — Introduction to Data Structures  
**Export Cutoff:** November 20, 2026, 12:00 UTC  
**Active Students:** 49

## 1. Executive Summary

Built a Python and DuckDB-based grade calculation pipeline to process course assessment data, apply syllabus grading rules, identify data-quality issues, and generate student- and professor-facing reports.

The pipeline successfully calculated grades for all 49 active students and generated assessment-level traceability.

**Key results:**
- 49 active students processed.
- Overall class average: 76.90%.
- Minimum grade: 52.30%.
- Maximum grade: 99.40%.
- 15 students scored below 70%.
- No missing or duplicate student grade records.

## 2. Technical Approach

**Tools:** Python, DuckDB, Pandas, SQL.

The pipeline:
1. Reads students, enrollments, assessments, questions, responses, assignment submissions, and regrade records from DuckDB.
2. Applies the November 20, 2026, 12:00 UTC cutoff.
3. Uses the latest valid regraded response instead of double-counting historical scores.
4. Applies late penalties, missing-work rules, and ungraded-assessment exclusions.
5. Drops the lowest eligible quiz for each student.
6. Calculates category percentages and weighted final grades.
7. Exports student grades and assessment-level calculation details.

Category weights are Quizzes (30%), Assignments (40%), and Midterm (30%). If a category has no eligible score, the remaining category weights are scaled proportionally.

## 3. Data Quality Findings

| Issue | Finding | Treatment |
|---|---|---|
| Regrade