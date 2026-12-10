-- views.sql - Digital Exam & Results Management System
-- views
--
-- A VIEW is a saved SELECT query that you can use like a table.
-- It stores no data of its own, so it always shows the latest records.
-- Run functions.sql first: these views use fn_percentage() and fn_weighted_score().
-- The app runs this file automatically when it starts.


-- v_student_results: every result with the student, course and assessment
-- names joined in. Example:
--   SELECT * FROM v_student_results WHERE student_id = '905005535';
CREATE OR REPLACE VIEW v_student_results AS
SELECT r.result_id,
       s.person_id                          AS student_id,
       s.first_name || ' ' || s.last_name   AS student_name,
       c.course_code,
       c.title                              AS course_title,
       a.assessment_id,
       a.title                              AS assessment_title,
       a.assessment_type,
       r.raw_score,
       a.max_score,
       fn_percentage(r.raw_score, a.max_score)              AS percentage,
       a.weight,
       fn_weighted_score(r.raw_score, a.max_score, a.weight, a.late_penalty)
                                                            AS weighted_score
FROM results r
JOIN students    s ON s.person_id     = r.student_id
JOIN assessments a ON a.assessment_id = r.assessment_id
JOIN courses     c ON c.course_code   = a.course_code;


-- v_course_totals: each student's weighted total for each course they take
-- (the "Course totals" table on the result slip). Example:
--   SELECT * FROM v_course_totals WHERE student_id = '905005535';
CREATE OR REPLACE VIEW v_course_totals AS
SELECT student_id,
       student_name,
       course_code,
       course_title,
       SUM(weighted_score)  AS weighted_total,
       SUM(weight)          AS weight_assessed,
       COUNT(*)             AS results_counted
FROM v_student_results
GROUP BY student_id, student_name, course_code, course_title;


-- v_course_summary: one row per course with its lecturer, how many students
-- have results in it and the average percentage. Example:
--   SELECT * FROM v_course_summary ORDER BY average_percentage DESC;
CREATE OR REPLACE VIEW v_course_summary AS
SELECT c.course_code,
       c.title,
       c.credit_hours,
       COALESCE(l.first_name || ' ' || l.last_name, 'Not assigned')  AS lecturer,
       COUNT(DISTINCT a.assessment_id)                               AS assessments,
       COUNT(DISTINCT r.student_id)                                  AS students,
       COUNT(r.result_id)                                            AS results,
       ROUND(AVG(r.raw_score / a.max_score * 100), 1)                AS average_percentage
FROM courses c
LEFT JOIN lecturers   l ON l.person_id   = c.lecturer_id
LEFT JOIN assessments a ON a.course_code = c.course_code
LEFT JOIN results     r ON r.assessment_id = a.assessment_id
GROUP BY c.course_code, c.title, c.credit_hours, l.first_name, l.last_name;


-- v_lecturer_courses: which lecturer teaches which course. Example:
--   SELECT * FROM v_lecturer_courses WHERE lecturer_id = 'LEC001';
CREATE OR REPLACE VIEW v_lecturer_courses AS
SELECT l.person_id                          AS lecturer_id,
       l.first_name || ' ' || l.last_name   AS lecturer_name,
       l.department,
       c.course_code,
       c.title                              AS course_title
FROM lecturers l
JOIN courses c ON c.lecturer_id = l.person_id;
