-- transactions.sql - Digital Exam & Results Management System
-- transactions (BEGIN, COMMIT, ROLLBACK)
--
-- A TRANSACTION groups several changes so they succeed or fail together.
--   BEGIN     starts the group
--   COMMIT    saves every change in the group
--   ROLLBACK  cancels every change in the group
--   SAVEPOINT marks a point you can roll back to without losing everything
--
-- Run each demo on its own in pgAdmin's Query Tool (highlight it, press F5)
-- and look at the SELECT results. The last demo removes the test student,
-- so the database ends the way it started.
--
-- The app uses transactions too: in database.py, "with self.__connection:"
-- runs BEGIN before a change, COMMIT if it works and ROLLBACK if it fails.


-- Demo 1: COMMIT - add a new student and their first result together
BEGIN;
INSERT INTO students (person_id, first_name, last_name, email, programme, level)
VALUES ('905009999', 'Test', 'Student', 'test.student@example.com',
        'BSc Information Technology', 1);
INSERT INTO results (result_id, student_id, assessment_id, raw_score)
VALUES ('RES900', '905009999', 'EXM002', 70);
COMMIT;

SELECT student_name, assessment_id, raw_score
FROM v_student_results WHERE student_id = '905009999';      -- 1 row: it was saved


-- Demo 2: ROLLBACK - change a score, then change our mind
BEGIN;
UPDATE results SET raw_score = 10 WHERE result_id = 'RES900';
SELECT raw_score FROM results WHERE result_id = 'RES900';    -- shows 10 inside the transaction
ROLLBACK;

SELECT raw_score FROM results WHERE result_id = 'RES900';    -- back to 70: nothing was saved


-- Demo 3: an error cancels the whole transaction
-- The trigger results_check_score refuses 150 (EXM002 is out of 100).
-- Run the BEGIN and the two UPDATEs: the second one gives an ERROR.
-- After an error PostgreSQL refuses everything until the transaction ends,
-- so then run ROLLBACK. The first UPDATE (75) is undone as well.
BEGIN;
UPDATE results SET raw_score = 75 WHERE result_id = 'RES900';
UPDATE results SET raw_score = 150 WHERE result_id = 'RES900';     -- ERROR from the trigger
ROLLBACK;

SELECT raw_score FROM results WHERE result_id = 'RES900';    -- still 70


-- Demo 4: SAVEPOINT - keep the first change, undo only the second
BEGIN;
UPDATE results SET raw_score = 72 WHERE result_id = 'RES900';      -- keep this
SAVEPOINT before_second_change;
UPDATE results SET raw_score = 5 WHERE result_id = 'RES900';       -- a mistake
ROLLBACK TO SAVEPOINT before_second_change;
COMMIT;

SELECT raw_score FROM results WHERE result_id = 'RES900';    -- 72


-- Every change above was written to the audit log by a trigger
SELECT action, result_id, old_score, new_score, changed_at
FROM results_audit WHERE result_id = 'RES900' ORDER BY audit_id;


-- Demo 5: a stored procedure runs as one transaction
-- sp_delete_student removes the results and the student together
CALL sp_delete_student('905009999');

SELECT COUNT(*) AS test_student_left
FROM students WHERE person_id = '905009999';                 -- 0
