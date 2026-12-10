# Exam & Results Database (DCOMP114 Database Systems)

This is the PostgreSQL backend for the **Digital Exam & Results Management System**, the PROG211 Object-Oriented Programming 1 project. The PyQt6 application stores all its data here.

> DCOMP114 Database Systems group project · Lecturer:. Mr. Ahmed Jelil Conteh.
## What is in this folder

| File | Contents |
| --- | --- |
| `../schema.sql` | Creates the 7 tables: keys, data types and constraints |
| `sample_data.sql` | Realistic sample data: 10 lecturers, 41 students, 12 courses, 30 assessments, 253 results |
| `views.sql` | 4 views |
| `functions.sql` | 4 functions and 2 stored procedures |
| `triggers.sql` | 3 triggers and the `results_audit` table |
| `indexes.sql` | 5 indexes |
| `transactions.sql` | `BEGIN` / `COMMIT` / `ROLLBACK` / `SAVEPOINT` demos |
| `queries.sql` | The SQL queries we run in the presentation |
| `physical_model.png` | The physical model diagram |
| `testing_results.md` | What we tested and the results |

## Setup

1. Install PostgreSQL (pgAdmin is included).
2. In pgAdmin, create a database called **`exam_results_db`**.
3. Open the **Query Tool** on it and run these files **in this order**:
   1. `schema.sql` (in the main project folder)
   2. `database/functions.sql`
   3. `database/views.sql` (the views use the functions)
   4. `database/indexes.sql`
   5. `database/triggers.sql`
   6. `database/sample_data.sql`
4. Run the queries in `queries.sql` and the demos in `transactions.sql` one at a time.

Every file can be run again safely, because each one uses `IF NOT EXISTS`, `CREATE OR REPLACE`, `DROP ... IF EXISTS` or `ON CONFLICT DO NOTHING`.

**With the app:** you don't need to do any of this by hand. When `main.py` starts, `database.py` creates the database if it is missing and runs the first five files. It adds the sample data itself if the tables are empty.

## Main features

- **7 tables** (`lecturers`, `students`, `courses`, `assessments`, `results`, `users`, `app_settings`), plus the `results_audit` log. All are normalised to **3NF**.
- **Keys and constraints:**
  - primary keys;
  - foreign keys with `ON DELETE RESTRICT`;
  - `CHECK` rules for level, credit hours, weight, score and the course code format;
  - `UNIQUE` for one result per assessment.
- **Views:** `v_student_results`, `v_course_totals`, `v_course_summary` and `v_lecturer_courses`.
- **Functions:** `fn_percentage`, `fn_weighted_score`, `fn_course_total` and `fn_student_average`.
- **Stored procedures:** `sp_record_result` and `sp_delete_student`.
- **Triggers:**
  - stop scores above the maximum;
  - stop a course's weights going over 100%;
  - log every change to a result in `results_audit`.
- **Indexes** on the columns the app searches and joins most.
- **Transactions:** demos in SQL. The app also wraps every change in a transaction (`with self.__connection:` in `database.py`).

## How it supports the OOP 1 application

| In the application | In the database |
| --- | --- |
| The classes `Student`, `Lecturer`, `Course`, `Exam` / `Coursework`, `Result`, `User`, `AppSettings` | One table each, with column names that match the attribute names |
| Add / Update / Delete buttons | `INSERT`, `UPDATE` and `DELETE` through psycopg2 with parameterised queries |
| `ExamManager.get_course_total()` and the result slip | `fn_course_total()` and `v_course_totals` give the same numbers |
| `Result.is_valid_score()` and the course weight check | The triggers `results_check_score` and `assessments_check_weight` enforce the same rules |
| Lecturer and student logins | The `users` table (with `linked_id`) and the lecturer and student indexes |
| Settings and logo | The `app_settings` table (`bytea` for the logo) |
| The **Database** page (Admin and Staff) | Reads `v_course_summary`, calls `fn_student_average()` and lists `results_audit`, so the view, function and trigger can be shown working in the app |

The physical model is in `physical_model.png`, and the test results are in `testing_results.md`. The full project README in the main folder covers the whole system.
