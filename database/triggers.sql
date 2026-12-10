-- triggers.sql - Digital Exam & Results Management System
-- triggers
--
-- A TRIGGER runs a function automatically when a row is inserted,
-- updated or deleted. These triggers protect the data even if someone
-- changes it in pgAdmin instead of the app.
-- This file is safe to run again (DROP TRIGGER IF EXISTS first).
-- The app runs this file automatically when it starts.


-- 1. A score can never be higher than the assessment's maximum score
--    (the same rule as Result.is_valid_score() in models.py)
CREATE OR REPLACE FUNCTION trg_check_score()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_max NUMERIC;
BEGIN
    SELECT max_score INTO v_max FROM assessments WHERE assessment_id = NEW.assessment_id;
    IF NEW.raw_score > v_max THEN
        RAISE EXCEPTION 'Score % is higher than the maximum score % for %.',
            NEW.raw_score, v_max, NEW.assessment_id;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS results_check_score ON results;
CREATE TRIGGER results_check_score
    BEFORE INSERT OR UPDATE ON results
    FOR EACH ROW EXECUTE FUNCTION trg_check_score();


-- 2. The weights of one course's assessments can't add up to more than 100%
CREATE OR REPLACE FUNCTION trg_check_course_weight()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_total NUMERIC;
BEGIN
    SELECT COALESCE(SUM(weight), 0) INTO v_total
    FROM assessments
    WHERE course_code = NEW.course_code
      AND assessment_id <> NEW.assessment_id;      -- leave out the row being changed
    IF v_total + NEW.weight > 100 THEN
        RAISE EXCEPTION 'The weights for % would add up to % percent (the most is 100).',
            NEW.course_code, v_total + NEW.weight;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS assessments_check_weight ON assessments;
CREATE TRIGGER assessments_check_weight
    BEFORE INSERT OR UPDATE ON assessments
    FOR EACH ROW EXECUTE FUNCTION trg_check_course_weight();


-- 3. Audit log: every time a result is added, changed or deleted,
--    a row is written to results_audit (who, what and when)
CREATE TABLE IF NOT EXISTS results_audit (
    audit_id       SERIAL        PRIMARY KEY,
    action         VARCHAR(10)   NOT NULL,          -- INSERT, UPDATE or DELETE
    result_id      VARCHAR(20)   NOT NULL,
    student_id     VARCHAR(20)   NOT NULL,
    assessment_id  VARCHAR(20)   NOT NULL,
    old_score      NUMERIC(7, 2),
    new_score      NUMERIC(7, 2),
    changed_by     VARCHAR(100)  NOT NULL DEFAULT CURRENT_USER,
    changed_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE FUNCTION trg_audit_results()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO results_audit (action, result_id, student_id, assessment_id, new_score)
        VALUES ('INSERT', NEW.result_id, NEW.student_id, NEW.assessment_id, NEW.raw_score);
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        IF NEW.raw_score IS DISTINCT FROM OLD.raw_score THEN     -- only real changes
            INSERT INTO results_audit (action, result_id, student_id, assessment_id,
                                       old_score, new_score)
            VALUES ('UPDATE', NEW.result_id, NEW.student_id, NEW.assessment_id,
                    OLD.raw_score, NEW.raw_score);
        END IF;
        RETURN NEW;
    ELSE
        INSERT INTO results_audit (action, result_id, student_id, assessment_id, old_score)
        VALUES ('DELETE', OLD.result_id, OLD.student_id, OLD.assessment_id, OLD.raw_score);
        RETURN OLD;
    END IF;
END;
$$;

DROP TRIGGER IF EXISTS results_audit_log ON results;
CREATE TRIGGER results_audit_log
    AFTER INSERT OR UPDATE OR DELETE ON results
    FOR EACH ROW EXECUTE FUNCTION trg_audit_results();
