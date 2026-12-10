# Database testing results

These are the results of running every SQL file on a fresh, empty PostgreSQL
database, then running `queries.sql` and `transactions.sql`.

The SQL files tested are `schema.sql`, `functions.sql`, `views.sql`,
`indexes.sql`, `triggers.sql`, `sample_data.sql`, `queries.sql` and
`transactions.sql`.

Each test below shows the expected result and the actual result. **Every test
passed.** The errors listed in the tables were planned: each test checked that
the database refuses bad data.

## 1. Creating the database

| Test | Expected | Result |
|---|---|---|
| Run `schema.sql`, `functions.sql`, `views.sql`, `indexes.sql`, `triggers.sql`, `sample_data.sql` on an empty database | No errors | Passed |
| Run all six files a **second time** | No errors, no duplicate rows | Passed: still 41 students and 253 results |
| Row counts after loading the sample data | 10 lecturers, 41 students, 12 courses, 30 assessments, 253 results | Passed |
| Start the app with an empty database | The app creates every table, view, function, index and trigger, then adds the sample data | Passed |

## 2. Constraints (tables, keys and rules)

| Test | Expected | Result |
|---|---|---|
| Student with `level = 7` | Refused by `CHECK (level BETWEEN 1 AND 4)` | Passed: `violates check constraint "students_level_check"` |
| Course code `PROG21` | Refused by the course code `CHECK` | Passed: `violates check constraint "courses_course_code_check"` |
| A second result for the same student and assessment | Refused by `UNIQUE (student_id, assessment_id)` | Passed: `violates unique constraint "one_result_per_assessment"` |
| Delete a student who still has results | Refused by the foreign key (`ON DELETE RESTRICT`) | Passed: `violates foreign key constraint "results_student_id_fkey"` |
| Add, update and delete the course `DTECHT102` | All three work | Passed, and the course was gone afterwards |

## 3. Views

| Test | Expected | Result |
|---|---|---|
| `v_course_totals` for Alusine Fofanah (905005535) | The same totals as the app's result slip | Passed: DCOMP101 88.50, DCOMP215 84.00, PROG211 82.00 |
| `v_course_summary` | 12 rows (one per course) with the lecturer, the number of students and the average | Passed: for example, PROG211 has 7 students with an average of 80.2% |
| `v_lecturer_courses` for LEC001 | DCOMP114 Database Systems | Passed |

## 4. Functions and stored procedures

| Test | Expected | Result |
|---|---|---|
| `fn_percentage(45, 60)` | 75.00 | Passed |
| `fn_weighted_score(40, 50, 40, 10)`: coursework with a 10% late penalty | 28.80 (the same as `Coursework.calculate_weighted_score()`) | Passed |
| `fn_course_total('905005535', 'PROG211')` | 82.00 (the app's `ExamManager.get_course_total()` also gives 82.0) | Passed |
| `fn_student_average('905005535')` | Alusine's average | Passed: 86.1 |
| `CALL sp_record_result('RES901', '905005535', 'EXM006', 52)` | The result is saved and shows in `v_student_results` | Passed |
| `CALL sp_delete_student('905009999')` | The student, their results and their account are removed together | Passed: 0 rows left |

## 5. Triggers

| Test | Expected | Result |
|---|---|---|
| Set a score of 500 on EXM002 (maximum 100) | Refused by `results_check_score` | Passed: `Score 500.00 is higher than the maximum score 100.00 for EXM002.` |
| Add a 20% exam to PROG211, which already has 100% | Refused by `assessments_check_weight` | Passed: `The weights for PROG211 would add up to 120.00 percent (the most is 100).` |
| Add, change and delete results | Each change is written to `results_audit` | Passed: loading the sample data wrote 253 `INSERT` rows; the transaction demos wrote `INSERT`, `UPDATE` and `DELETE` rows |
| Save a result with the same score again | No audit row (nothing really changed) | Passed |

The app checks the same two rules in Python (`Result.is_valid_score()` and
`ExamManager.__check_course_weight()`). The app explains the problem before
the data is sent, and the database still protects the data if someone edits
it directly in pgAdmin.

## 6. Transactions

| Demo | Expected | Result |
|---|---|---|
| 1. `BEGIN`, add a student and a result, `COMMIT` | Both rows saved | Passed: Test Student, EXM002, 70.00 |
| 2. `BEGIN`, change the score to 10, `ROLLBACK` | Score back to 70 | Passed: 10.00 inside the transaction, 70.00 after |
| 3. `BEGIN`, change the score to 75, then to 150 (error), `ROLLBACK` | Both changes cancelled | Passed: the trigger refused 150 and the score stayed 70.00 |
| 4. `SAVEPOINT`: keep 72, undo 5 | Score 72 | Passed: 72.00 |
| 5. `CALL sp_delete_student` | Test student removed | Passed: 0 left, so the database ended as it started |

## 7. Indexes

`pg_indexes` lists the 5 indexes we made:

- `idx_results_assessment`
- `idx_assessments_course`
- `idx_courses_lecturer`
- `idx_students_name`
- `idx_students_email`

PostgreSQL also made indexes for each primary key and `UNIQUE` rule. That
gives 16 indexes in total.

## 8. Frontend and database together

We tested the app against PostgreSQL for each of the four roles: Admin,
Staff, Lecturer and Student.

- **Accounts.** Sign-up, log in, creating accounts and resetting passwords
  are all saved in `users`.
- **Records.** Add, Update and Delete on every page change the matching table.
- **Database page.** It shows all 12 courses from `v_course_summary`, the top 10
  students from `fn_student_average()` and the change history. After a score is
  changed on the Results page, the new `UPDATE` row (old and new score) appears
  at the top of the history.
- **Settings.** The settings and the logo are saved in `app_settings`, and
  they are still there after the app restarts.
- **Course totals.** The app and the database give the same totals. We compared
  all 102 course totals and all 253 weighted scores from the Python classes with
  `v_course_totals`, `fn_course_total()` and `v_student_results`, and found
  0 differences.