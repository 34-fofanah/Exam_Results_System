-- functions.sql - Digital Exam & Results Management System
-- functions and stored procedures
--
-- A FUNCTION calculates something and returns a value, so it can be used
-- inside a SELECT. A PROCEDURE carries out a job (for example saving a
-- result) and is started with CALL.
-- "CREATE OR REPLACE" means this file is safe to run again.
-- The app runs this file automatically when it starts.


-- fn_percentage: a score as a percentage of the maximum score
-- Example: SELECT fn_percentage(45, 60);   -->  75.00
CREATE OR REPLACE FUNCTION fn_percentage(p_score NUMERIC, p_max_score NUMERIC)
RETURNS NUMERIC
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT ROUND(p_score / NULLIF(p_max_score, 0) * 100, 2);
$$;


-- fn_weighted_score: one score's share of the course total.
-- Exams:      score / max score x weight
-- Coursework: the same, minus the late penalty (exams have no penalty, so NULL -> 0)
-- Same rule as calculate_weighted_score() in the Exam and Coursework classes.
-- Example: SELECT fn_weighted_score(40, 50, 40, 10);   -->  28.80
CREATE OR REPLACE FUNCTION fn_weighted_score(p_score NUMERIC, p_max_score NUMERIC,
                                             p_weight NUMERIC, p_late_penalty NUMERIC)
RETURNS NUMERIC
LANGUAGE sql
IMMUTABLE
AS $$
    SELECT ROUND(p_score / NULLIF(p_max_score, 0) * p_weight
                 * (1 - COALESCE(p_late_penalty, 0) / 100), 2);
$$;


-- fn_course_total: a student's weighted total for one course (out of 100)
-- Same calculation as ExamManager.get_course_total() in manager.py.
-- Example: SELECT fn_course_total('905005535', 'PROG211');
CREATE OR REPLACE FUNCTION fn_course_total(p_student_id VARCHAR, p_course_code VARCHAR)
RETURNS NUMERIC
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(SUM(fn_weighted_score(r.raw_score, a.max_score, a.weight,
                                          a.late_penalty)), 0)
    FROM results r
    JOIN assessments a ON a.assessment_id = r.assessment_id
    WHERE r.student_id = p_student_id
      AND a.course_code = p_course_code;
$$;


-- fn_student_average: a student's average percentage over all their results
-- Returns NULL when the student has no results yet.
-- Example: SELECT fn_student_average('905005535');
CREATE OR REPLACE FUNCTION fn_student_average(p_student_id VARCHAR)
RETURNS NUMERIC
LANGUAGE sql
STABLE
AS $$
    SELECT ROUND(AVG(r.raw_score / a.max_score * 100), 1)
    FROM results r
    JOIN assessments a ON a.assessment_id = r.assessment_id
    WHERE r.student_id = p_student_id;
$$;


-- sp_record_result: save a score. Adds a new result, or changes the score
-- if the student already has a result for that assessment.
-- It checks the student and assessment exist before saving.
-- Example: CALL sp_record_result('RES900', '905005535', 'EXM006', 52);
CREATE OR REPLACE PROCEDURE sp_record_result(p_result_id VARCHAR, p_student_id VARCHAR,
                                             p_assessment_id VARCHAR, p_score NUMERIC)
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM students WHERE person_id = p_student_id) THEN
        RAISE EXCEPTION 'No student with ID %.', p_student_id;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM assessments WHERE assessment_id = p_assessment_id) THEN
        RAISE EXCEPTION 'No assessment with ID %.', p_assessment_id;
    END IF;

    INSERT INTO results (result_id, student_id, assessment_id, raw_score)
    VALUES (p_result_id, p_student_id, p_assessment_id, p_score)
    ON CONFLICT (student_id, assessment_id)
        DO UPDATE SET raw_score = EXCLUDED.raw_score;
END;
$$;


-- sp_delete_student: remove a student together with their results and
-- their login account. Everything happens in one transaction, so either
-- all of it is deleted or (if anything fails) none of it is.
-- Example: CALL sp_delete_student('905009999');
CREATE OR REPLACE PROCEDURE sp_delete_student(p_student_id VARCHAR)
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM students WHERE person_id = p_student_id) THEN
        RAISE EXCEPTION 'No student with ID %.', p_student_id;
    END IF;
    DELETE FROM results WHERE student_id = p_student_id;
    DELETE FROM users   WHERE linked_id  = p_student_id AND role = 'Student';
    DELETE FROM students WHERE person_id = p_student_id;
END;
$$;
