# Data Engineering Take-Home Assignment

**Course:** CS 115 – Introduction to Data Structures  
**Term:** Fall 2026  
**Candidate:** Sonali More

## Project Overview
This project analyzes a course gradebook dataset using Python, Pandas, SQL, and DuckDB to calculate student grades, identify data-quality issues, and generate student and professor reports.

## Key Tasks Completed
- Calculated grades for all 49 active students using the provided grading rules.
- Applied category weights, late penalties, missing-work rules, regrades, and lowest-quiz drops.
- Excluded assessments with incomplete grading.
- Generated detailed grade calculations and traceability.
- Analyzed student-level topic performance and learning gaps.
- Identified class-wide struggling topics and students requiring additional support.
- Prepared professor-facing grade rankings and section averages.

## Technology Stack
- Python
- Pandas
- DuckDB
- SQL
- CSV and Markdown

## Project Structure
```text
├── calculate_grades.py
├── explore.py
├── inspect_professor.py
├── inspect_s1018.py
├── queries/
├── data/
│   ├── SCHEMA.md
│   └── syllabus.md
├── grades.csv
├── grade_details.csv
├── explanations.md
├── student_view.md
├── professor_view.md
├── reply_to_professor.md
├── REPORT.md
└── requirements.txt
```

## How to Run

1. Clone the repository:
```bash
git clone https://github.com/sonalim03/data-engineering-take-home.git
cd data-engineering-take-home
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Place the authorized source dataset in the `data/` directory.

4. Run the grade calculation:
```bash
python calculate_grades.py
```

## Deliverables
- `grades.csv` – Final calculated student grades.
- `grade_details.csv` – Detailed grade calculation and traceability.
- `REPORT.md` – Project summary and findings.
- `student_view.md` – Individual student performance analysis.
- `professor_view.md` – Class performance and intervention insights.
- `reply_to_professor.md` – Ranked student list and section averages.

## Data Handling
Raw gradebook database and source CSV files are excluded from version control to avoid exposing student records. Only authorized datasets should be used when reproducing the analysis.

## Author
**Sonali More**  
GitHub: [@sonalim03](https://github.com/sonalim03)
