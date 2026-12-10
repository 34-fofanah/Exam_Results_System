-- indexes.sql - Digital Exam & Results Management System
-- indexes
--
-- An INDEX works like the index at the back of a book: PostgreSQL can
-- jump straight to the matching rows instead of reading the whole table.
-- Primary keys and UNIQUE rules get an index automatically, so these
-- cover the other columns the app searches and joins on most.
-- "IF NOT EXISTS" makes this file safe to run again.
-- The app runs this file automatically when it starts.


-- Finding all the results for one assessment
-- (results(student_id) is already covered by the UNIQUE rule
--  one_result_per_assessment, which starts with student_id)
CREATE INDEX IF NOT EXISTS idx_results_assessment ON results (assessment_id);

-- Finding all the assessments of one course
CREATE INDEX IF NOT EXISTS idx_assessments_course ON assessments (course_code);

-- Finding the courses a lecturer teaches (used for lecturer logins)
CREATE INDEX IF NOT EXISTS idx_courses_lecturer ON courses (lecturer_id);

-- Searching students by name, whatever the capital letters
CREATE INDEX IF NOT EXISTS idx_students_name ON students (LOWER(last_name), LOWER(first_name));

-- Matching a student's email when they sign up
CREATE INDEX IF NOT EXISTS idx_students_email ON students (LOWER(email));
