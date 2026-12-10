-- queries.sql - Digital Exam & Results Management System
-- The SQL queries we run during the presentation
--
-- Run one query at a time in pgAdmin's Query Tool: highlight it, press F5.
-- Text goes in 'single quotes'. % in LIKE / ILIKE means "anything here".
-- Section 2 changes data, then puts it back, so the database is left as it was.


-- 1. READ (SELECT): look at the data

-- Every row in each table
SELECT * FROM lecturers   ORDER BY person_id;
SELECT * FROM students    ORDER BY person_id;
SELECT * FROM courses     ORDER BY course_code;
SELECT * FROM assessments ORDER BY assessment_id;
SELECT * FROM results     ORDER BY result_id;
SELECT username, full_name, email, role, linked_id FROM users ORDER BY username;

-- How many rows each table has
SELECT (SELECT COUNT(*) FROM students)    AS students,
       (SELECT COUNT(*) FROM lecturers)   AS lecturers,
       (SELECT COUNT(*) FROM courses)     AS courses,
       (SELECT COUNT(*) FROM assessments) AS assessments,
       (SELECT COUNT(*) FROM results)     AS results;

-- Search a student by ID, or by part of the name (the same search as the app)
SELECT * FROM students WHERE person_id = '905005535';
SELECT * FROM students
WHERE first_name ILIKE '%isata%' OR last_name ILIKE '%isata%';

-- Students in level 3, A to Z by surname
SELECT person_id, first_name, last_name, programme
FROM students WHERE level = 3 ORDER BY last_name, first_name;

-- Courses with the name of their lecturer (INNER JOIN)
SELECT c.course_code, c.title, l.first_name || ' ' || l.last_name AS lecturer
FROM courses c
JOIN lecturers l ON l.person_id = c.lecturer_id
ORDER BY c.course_code;

-- Courses that have no lecturer yet (LEFT JOIN keeps them)
SELECT c.course_code, c.title
FROM courses c
LEFT JOIN lecturers l ON l.person_id = c.lecturer_id
WHERE l.person_id IS NULL;

-- One student's results (the data behind the result slip)
SELECT s.first_name || ' ' || s.last_name AS student,
       a.course_code, a.title AS assessment, r.raw_score, a.max_score
FROM results r
JOIN students s    ON s.person_id = r.student_id
JOIN assessments a ON a.assessment_id = r.assessment_id
WHERE r.student_id = '905005535'
ORDER BY a.course_code;

-- Average percentage in each course, best first (GROUP BY + aggregate)
SELECT a.course_code,
       ROUND(AVG(r.raw_score / a.max_score * 100), 1) AS average_percentage,
       COUNT(*) AS results
FROM results r
JOIN assessments a ON a.assessment_id = r.assessment_id
GROUP BY a.course_code
ORDER BY average_percentage DESC;

-- Courses with more than 8 students (HAVING filters groups)
SELECT a.course_code, COUNT(DISTINCT r.student_id) AS students
FROM results r
JOIN assessments a ON a.assessment_id = r.assessment_id
GROUP BY a.course_code
HAVING COUNT(DISTINCT r.student_id) > 8
ORDER BY students DESC;

-- Students who scored above the class average in the PROG211 exam (subquery)
SELECT s.first_name || ' ' || s.last_name AS student, r.raw_score
FROM results r
JOIN students s ON s.person_id = r.student_id
WHERE r.assessment_id = 'EXM002'
  AND r.raw_score > (SELECT AVG(raw_score) FROM results WHERE assessment_id = 'EXM002')
ORDER BY r.raw_score DESC;

-- Students with no results yet
SELECT person_id, first_name, last_name
FROM students s
WHERE NOT EXISTS (SELECT 1 FROM results r WHERE r.student_id = s.person_id);


-- 2. CREATE, UPDATE, DELETE: change data (the app's Add, Update and Delete)

-- Add (INSERT)
INSERT INTO courses (course_code, title, credit_hours, lecturer_id)
VALUES ('DTECHT102', 'Fundamentals of Computer Systems', 3, 'LEC005');

-- Change (UPDATE)
UPDATE courses SET credit_hours = 4 WHERE course_code = 'DTECHT102';
SELECT * FROM courses WHERE course_code = 'DTECHT102';

-- Remove (DELETE)
DELETE FROM courses WHERE course_code = 'DTECHT102';

-- The constraints refuse bad data (each of these gives an ERROR on purpose)
INSERT INTO students VALUES ('905000001', 'Bad', 'Level', 'bad@example.com', 'BSc IT', 7);
                                                          -- level must be 1 to 4 (CHECK)
INSERT INTO courses VALUES ('PROG21', 'Bad code', 3, NULL);
                                                          -- code must be letters + 3 digits
INSERT INTO results VALUES ('RES998', '905005535', 'EXM002', 50);
                                                          -- one result per assessment (UNIQUE)
DELETE FROM students WHERE person_id = '905005535';
                                                          -- still has results (FOREIGN KEY)


-- 3. VIEWS (database/views.sql)

SELECT * FROM v_student_results WHERE student_id = '905005535';
SELECT * FROM v_course_totals   WHERE student_id = '905005535';
SELECT * FROM v_course_summary  ORDER BY average_percentage DESC;
SELECT * FROM v_lecturer_courses WHERE lecturer_id = 'LEC001';


-- 4. FUNCTIONS AND STORED PROCEDURES (database/functions.sql)

SELECT fn_percentage(45, 60);                          -- 75.0
SELECT fn_course_total('905005535', 'PROG211');        -- 82.00, same as the app
SELECT fn_student_average('905005535');

-- Each student's average, best first (a function inside a query)
SELECT person_id, first_name || ' ' || last_name AS student,
       fn_student_average(person_id) AS average
FROM students
ORDER BY average DESC NULLS LAST
LIMIT 10;

-- Save a score with the procedure, look at it, then remove it again
CALL sp_record_result('RES901', '905005535', 'EXM006', 52);
SELECT * FROM v_student_results WHERE result_id = 'RES901';
DELETE FROM results WHERE result_id = 'RES901';


-- 5. TRIGGERS (database/triggers.sql)

-- A score above the maximum is refused (ERROR on purpose)
UPDATE results SET raw_score = 500 WHERE result_id = 'RES001';

-- Course weights can't go over 100% (ERROR on purpose: PROG211 already has 100%)
INSERT INTO assessments (assessment_id, assessment_type, title, course_code,
                         max_score, weight, duration_minutes, venue)
VALUES ('EXM099', 'Exam', 'Extra exam', 'PROG211', 100, 20, 60, 'Hall A');

-- Every added, changed or deleted result is written to the audit log
SELECT * FROM results_audit ORDER BY audit_id DESC LIMIT 10;


-- 6. INDEXES (database/indexes.sql)

-- List the indexes
SELECT tablename, indexname FROM pg_indexes
WHERE schemaname = 'public' ORDER BY tablename, indexname;

-- EXPLAIN shows how PostgreSQL will run a query. With bigger tables it uses
-- idx_results_assessment instead of reading every row.
EXPLAIN SELECT * FROM results WHERE assessment_id = 'EXM002';
