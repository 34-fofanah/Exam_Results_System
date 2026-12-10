-- schema.sql - Digital Exam & Results Management System
-- PostgreSQL tables
--
-- One table for each class in models.py. Column names match the
-- attribute names in the classes.
--
-- How to use: create a database called exam_results_db in pgAdmin,
-- then run this file in its Query Tool. The app also runs it
-- automatically when it starts. "IF NOT EXISTS" means running it
-- again is safe: existing tables and data are kept.
--
-- The views, indexes, functions, procedures and triggers are in
-- database/advanced_features.sql (the app runs that file too).


-- ---------- Lecturers (class Lecturer) ----------
CREATE TABLE IF NOT EXISTS lecturers (
    person_id       VARCHAR(20)  PRIMARY KEY,
    first_name      VARCHAR(50)  NOT NULL,
    last_name       VARCHAR(50)  NOT NULL,
    email           VARCHAR(100) NOT NULL,
    department      VARCHAR(100) NOT NULL,
    specialisation  VARCHAR(100) NOT NULL
);

-- ---------- Students (class Student) ----------
CREATE TABLE IF NOT EXISTS students (
    person_id   VARCHAR(20)  PRIMARY KEY,
    first_name  VARCHAR(50)  NOT NULL,
    last_name   VARCHAR(50)  NOT NULL,
    email       VARCHAR(100) NOT NULL,
    programme   VARCHAR(100) NOT NULL,
    level       SMALLINT     NOT NULL CHECK (level BETWEEN 1 AND 4)
);

-- ---------- Courses (class Course) ----------
-- lecturer_id links to lecturers. It can be empty (NULL) if no lecturer is assigned.
CREATE TABLE IF NOT EXISTS courses (
    course_code   VARCHAR(10)  PRIMARY KEY
                  CHECK (course_code ~ '^[A-Z]{2,6}[0-9]{3}$'),
    title         VARCHAR(150) NOT NULL,
    credit_hours  SMALLINT     NOT NULL CHECK (credit_hours BETWEEN 1 AND 10),
    lecturer_id   VARCHAR(20)  REFERENCES lecturers (person_id) ON DELETE RESTRICT
);

-- ---------- Assessments (classes Exam and Coursework) ----------
-- Both types share one table. assessment_type says which one it is.
-- Exam rows use duration_minutes and venue; Coursework rows use
-- due_date and late_penalty. The other two columns stay empty.
CREATE TABLE IF NOT EXISTS assessments (
    assessment_id     VARCHAR(20)  PRIMARY KEY,
    assessment_type   VARCHAR(10)  NOT NULL CHECK (assessment_type IN ('Exam', 'Coursework')),
    title             VARCHAR(150) NOT NULL,
    course_code       VARCHAR(10)  NOT NULL REFERENCES courses (course_code) ON DELETE RESTRICT,
    max_score         NUMERIC(7, 2) NOT NULL CHECK (max_score > 0),
    weight            NUMERIC(5, 2) NOT NULL CHECK (weight > 0 AND weight <= 100),
    duration_minutes  INTEGER       CHECK (duration_minutes > 0),
    venue             VARCHAR(100),
    due_date          DATE,
    late_penalty      NUMERIC(5, 2) CHECK (late_penalty BETWEEN 0 AND 100),
    CONSTRAINT exam_or_coursework_details CHECK (
        (assessment_type = 'Exam'
            AND duration_minutes IS NOT NULL AND venue IS NOT NULL)
        OR
        (assessment_type = 'Coursework'
            AND due_date IS NOT NULL AND late_penalty IS NOT NULL)
    )
);

-- ---------- Results (class Result) ----------
-- Links one student to one assessment. A student can only have
-- one result per assessment (the UNIQUE rule).
CREATE TABLE IF NOT EXISTS results (
    result_id      VARCHAR(20)   PRIMARY KEY,
    student_id     VARCHAR(20)   NOT NULL REFERENCES students (person_id) ON DELETE RESTRICT,
    assessment_id  VARCHAR(20)   NOT NULL REFERENCES assessments (assessment_id) ON DELETE RESTRICT,
    raw_score      NUMERIC(7, 2) NOT NULL CHECK (raw_score >= 0),
    CONSTRAINT one_result_per_assessment UNIQUE (student_id, assessment_id)
);

-- ---------- Users (class User in auth.py) ----------
-- Accounts that can log in. The password itself is never stored: only a
-- PBKDF2-SHA256 hash and the random salt used to make it.
-- role:      Admin and Staff manage records; Lecturer and Student only view.
-- linked_id: for a Student account, their campus ID; for a Lecturer, their staff ID.
-- avatar:    the profile picture (a PNG image), or empty.
CREATE TABLE IF NOT EXISTS users (
    username       VARCHAR(30)  PRIMARY KEY CHECK (username ~ '^[a-z0-9_.]{3,30}$'),
    full_name      VARCHAR(100) NOT NULL,
    email          VARCHAR(100) NOT NULL UNIQUE,
    password_hash  CHAR(64)     NOT NULL,
    salt           CHAR(32)     NOT NULL,
    role           VARCHAR(10)  NOT NULL DEFAULT 'Staff'
                   CHECK (role IN ('Admin', 'Staff', 'Lecturer', 'Student')),
    linked_id      VARCHAR(20),
    avatar         BYTEA,
    created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- One account per student or lecturer record
CREATE UNIQUE INDEX IF NOT EXISTS users_linked_id_key ON users (linked_id)
    WHERE linked_id IS NOT NULL;

-- ---------- App settings (class AppSettings in settings.py) ----------
-- Institution details and the app logo, set by the Admin on the Settings page.
CREATE TABLE IF NOT EXISTS app_settings (
    setting_key   VARCHAR(50) PRIMARY KEY,
    text_value    TEXT,
    binary_value  BYTEA
);
