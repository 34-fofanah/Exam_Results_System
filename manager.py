# manager.py - Digital Exam & Results Management System
# ExamManager - data structures and CRUD
# ExamManager keeps every object in memory using dictionaries and a list,
# and gives the GUI simple methods to Add, Update, Delete and Display them.
# If it is given a Database, every change is also saved to PostgreSQL.

import random

from models import Person, Student, Lecturer, Course, Assessment, Exam, Coursework, Result


class ExamManager:
    """Stores and manages all students, lecturers, courses, assessments and results."""

    def __init__(self, database=None):
        # The Database object (or None = keep data in memory only)
        self.__db = database
        # Dictionaries: find any object instantly by its ID   {ID: object}
        self.__students = {}
        self.__lecturers = {}
        self.__courses = {}
        self.__assessments = {}
        # List: results are kept in the order they were added
        self.__results = []


    # Private helpers (used by the update methods)

    @staticmethod
    def __apply_changes(obj, changes, save=None):
        """Change several attributes at once, then save. If anything fails, undo it all."""
        old_values = {}
        try:
            for name, value in changes.items():
                prop = getattr(type(obj), name, None)
                if not isinstance(prop, property) or prop.fset is None:
                    raise ValueError(f"'{name}' cannot be changed.")
                old_values[name] = getattr(obj, name)
                setattr(obj, name, value)          # goes through the setter = validation
            if save is not None:
                save(obj)                          # write the new values to PostgreSQL
        except Exception:
            for name, value in old_values.items():  # undo what was already changed
                setattr(obj, name, value)
            raise

    def __saver(self, method_name):
        """The Database save method to use, or None when there is no database."""
        return getattr(self.__db, method_name) if self.__db else None

    @staticmethod
    def __clean_id(value):
        return str(value).strip().upper()


    # STUDENTS

    def add_student(self, student):
        if not isinstance(student, Student):
            raise TypeError("Only a Student object can be added.")
        if student.person_id in self.__students or student.person_id in self.__lecturers:
            raise ValueError(f"The ID {student.person_id} is already in use.")
        if self.__db:
            self.__db.save_student(student)        # save first: if it fails, nothing changes
        self.__students[student.person_id] = student

    def find_student(self, student_id):
        return self.__students.get(self.__clean_id(student_id))

    def update_student(self, student_id, **changes):
        student = self.find_student(student_id)
        if student is None:
            raise ValueError(f"No student with ID {student_id}.")
        self.__apply_changes(student, changes, self.__saver("save_student"))

    def delete_student(self, student_id):
        student = self.find_student(student_id)
        if student is None:
            raise ValueError(f"No student with ID {student_id}.")
        if self.get_results_for_student(student.person_id):
            raise ValueError(f"{student.full_name} still has results. Delete those results first.")
        if self.__db:
            self.__db.delete_student(student.person_id)
        del self.__students[student.person_id]

    def get_all_students(self):
        return list(self.__students.values())


    # LECTURERS

    def add_lecturer(self, lecturer):
        if not isinstance(lecturer, Lecturer):
            raise TypeError("Only a Lecturer object can be added.")
        if lecturer.person_id in self.__lecturers or lecturer.person_id in self.__students:
            raise ValueError(f"The ID {lecturer.person_id} is already in use.")
        if self.__db:
            self.__db.save_lecturer(lecturer)
        self.__lecturers[lecturer.person_id] = lecturer

    def find_lecturer(self, lecturer_id):
        return self.__lecturers.get(self.__clean_id(lecturer_id))

    def update_lecturer(self, lecturer_id, **changes):
        lecturer = self.find_lecturer(lecturer_id)
        if lecturer is None:
            raise ValueError(f"No lecturer with ID {lecturer_id}.")
        self.__apply_changes(lecturer, changes, self.__saver("save_lecturer"))

    def delete_lecturer(self, lecturer_id):
        lecturer = self.find_lecturer(lecturer_id)
        if lecturer is None:
            raise ValueError(f"No lecturer with ID {lecturer_id}.")
        taught = [c.course_code for c in self.__courses.values() if c.lecturer is lecturer]
        if taught:
            raise ValueError(f"{lecturer.full_name} still teaches {', '.join(taught)}. "
                             "Assign another lecturer first.")
        if self.__db:
            self.__db.delete_lecturer(lecturer.person_id)
        del self.__lecturers[lecturer.person_id]

    def get_all_lecturers(self):
        return list(self.__lecturers.values())


    # COURSES

    def add_course(self, course):
        if not isinstance(course, Course):
            raise TypeError("Only a Course object can be added.")
        if course.course_code in self.__courses:
            raise ValueError(f"The course {course.course_code} already exists.")
        if course.lecturer is not None and course.lecturer.person_id not in self.__lecturers:
            raise ValueError(f"Add the lecturer {course.lecturer.person_id} first.")
        if self.__db:
            self.__db.save_course(course)
        self.__courses[course.course_code] = course

    def find_course(self, course_code):
        return self.__courses.get(self.__clean_id(course_code))

    def update_course(self, course_code, **changes):
        course = self.find_course(course_code)
        if course is None:
            raise ValueError(f"No course with code {course_code}.")
        self.__apply_changes(course, changes, self.__saver("save_course"))

    def assign_lecturer_to_course(self, course_code, lecturer_id):
        course = self.find_course(course_code)
        lecturer = self.find_lecturer(lecturer_id)
        if course is None:
            raise ValueError(f"No course with code {course_code}.")
        if lecturer is None:
            raise ValueError(f"No lecturer with ID {lecturer_id}.")
        old_lecturer = course.lecturer
        course.assign_lecturer(lecturer)
        self.__save_course_or_undo(course, old_lecturer)

    def unassign_lecturer_from_course(self, course_code):
        course = self.find_course(course_code)
        if course is None:
            raise ValueError(f"No course with code {course_code}.")
        old_lecturer = course.lecturer
        course.remove_lecturer()
        self.__save_course_or_undo(course, old_lecturer)

    def __save_course_or_undo(self, course, old_lecturer):
        if not self.__db:
            return
        try:
            self.__db.save_course(course)
        except Exception:
            if old_lecturer is None:               # put the old lecturer back
                course.remove_lecturer()
            else:
                course.assign_lecturer(old_lecturer)
            raise

    def delete_course(self, course_code):
        course = self.find_course(course_code)
        if course is None:
            raise ValueError(f"No course with code {course_code}.")
        if any(a.course is course for a in self.__assessments.values()):
            raise ValueError(f"{course.course_code} still has assessments. Delete those first.")
        if self.__db:
            self.__db.delete_course(course.course_code)
        del self.__courses[course.course_code]

    def get_all_courses(self):
        return list(self.__courses.values())


    # ASSESSMENTS (Exam and Coursework)

    def add_assessment(self, assessment):
        if not isinstance(assessment, Assessment):
            raise TypeError("Only an Exam or Coursework object can be added.")
        if assessment.assessment_id in self.__assessments:
            raise ValueError(f"The assessment {assessment.assessment_id} already exists.")
        if assessment.course.course_code not in self.__courses:
            raise ValueError(f"Add the course {assessment.course.course_code} first.")
        self.__check_course_weight(assessment.course, assessment.weight)
        if self.__db:
            self.__db.save_assessment(assessment)
        self.__assessments[assessment.assessment_id] = assessment

    def find_assessment(self, assessment_id):
        return self.__assessments.get(self.__clean_id(assessment_id))

    def update_assessment(self, assessment_id, **changes):
        assessment = self.find_assessment(assessment_id)
        if assessment is None:
            raise ValueError(f"No assessment with ID {assessment_id}.")
        if "weight" in changes:
            self.__check_course_weight(assessment.course, changes["weight"],
                                       leave_out=assessment.assessment_id)
        # max_score can't go below a score that is already saved
        if "max_score" in changes:
            for result in self.get_results_for_assessment(assessment.assessment_id):
                if float(changes["max_score"]) < result.raw_score:
                    raise ValueError(f"Max score can't be below the saved score "
                                     f"of {result.raw_score:g} ({result.result_id}).")
        self.__apply_changes(assessment, changes, self.__saver("save_assessment"))

    def delete_assessment(self, assessment_id):
        assessment = self.find_assessment(assessment_id)
        if assessment is None:
            raise ValueError(f"No assessment with ID {assessment_id}.")
        if self.get_results_for_assessment(assessment.assessment_id):
            raise ValueError(f"{assessment.assessment_id} still has results. Delete those first.")
        if self.__db:
            self.__db.delete_assessment(assessment.assessment_id)
        del self.__assessments[assessment.assessment_id]

    def get_all_assessments(self):
        return list(self.__assessments.values())

    def __check_course_weight(self, course, weight, leave_out=None):
        """The weights of one course's assessments can't add up to more than 100%.
        (The database checks this too, with the trigger assessments_check_weight.)"""
        others = sum(a.weight for a in self.__assessments.values()
                     if a.course is course and a.assessment_id != leave_out)
        try:
            total = others + float(weight)
        except (TypeError, ValueError):
            return          # not a number: the Assessment class gives the error
        if total > 100:
            raise ValueError(f"The weights for {course.course_code} would add up to "
                             f"{total:g}% (the most is 100%). {course.course_code} "
                             f"already has {others:g}% assigned.")


    # RESULTS (stored in a list)

    def add_result(self, result):
        if not isinstance(result, Result):
            raise TypeError("Only a Result object can be added.")
        if self.find_result(result.result_id) is not None:
            raise ValueError(f"The result {result.result_id} already exists.")
        if result.student.person_id not in self.__students:
            raise ValueError(f"Add the student {result.student.person_id} first.")
        if result.assessment.assessment_id not in self.__assessments:
            raise ValueError(f"Add the assessment {result.assessment.assessment_id} first.")
        for existing in self.__results:
            if (existing.student is result.student
                    and existing.assessment is result.assessment):
                raise ValueError(f"{result.student.full_name} already has a result for "
                                 f"{result.assessment.assessment_id} ({existing.result_id}).")
        if self.__db:
            self.__db.save_result(result)
        self.__results.append(result)

    def find_result(self, result_id):
        result_id = self.__clean_id(result_id)
        for result in self.__results:
            if result.result_id == result_id:
                return result
        return None

    def update_result(self, result_id, raw_score):
        result = self.find_result(result_id)
        if result is None:
            raise ValueError(f"No result with ID {result_id}.")
        self.__apply_changes(result, {"raw_score": raw_score}, self.__saver("save_result"))

    def delete_result(self, result_id):
        result = self.find_result(result_id)
        if result is None:
            raise ValueError(f"No result with ID {result_id}.")
        if self.__db:
            self.__db.delete_result(result.result_id)
        self.__results.remove(result)

    def get_all_results(self):
        return list(self.__results)        # a copy, so the real list stays protected

    def get_results_for_student(self, student_id):
        student_id = self.__clean_id(student_id)
        return [r for r in self.__results if r.student.person_id == student_id]

    def get_results_for_assessment(self, assessment_id):
        assessment_id = self.__clean_id(assessment_id)
        return [r for r in self.__results if r.assessment.assessment_id == assessment_id]

    def get_course_total(self, student_id, course_code):
        """Add up a student's weighted scores for one course (out of 100)."""
        course_code = self.__clean_id(course_code)
        return round(sum(r.weighted_score for r in self.get_results_for_student(student_id)
                         if r.assessment.course.course_code == course_code), 2)

    # DISPLAY

    def display_all(self, limit=None):
        """Print every record (or only the first 'limit' of each kind)."""
        sections = (
            ("STUDENTS", self.get_all_students()),
            ("LECTURERS", self.get_all_lecturers()),
            ("COURSES", self.get_all_courses()),
            ("ASSESSMENTS", self.get_all_assessments()),
            ("RESULTS", self.get_all_results()),
        )
        for title, items in sections:
            print(f"\n===== {title} ({len(items)}) =====")
            if not items:
                print("(none)")
            for item in items[:limit]:
                print(item)
            if limit is not None and len(items) > limit:
                print(f"... and {len(items) - limit} more")


    # DATABASE: load everything saved in PostgreSQL into memory

    def load_from_database(self):
        """Rebuild all the objects from the database rows (only when the manager is empty)."""
        if not self.__db:
            raise ValueError("There is no database to load from.")
        database, self.__db = self.__db, None      # don't save back what we are loading
        try:
            for row in database.load_lecturers():
                self.add_lecturer(Lecturer(*row))
            for row in database.load_students():
                self.add_student(Student(*row))
            for code, title, credit_hours, lecturer_id in database.load_courses():
                lecturer = self.find_lecturer(lecturer_id) if lecturer_id else None
                self.add_course(Course(code, title, credit_hours, lecturer))
            for (a_id, a_type, title, code, max_score, weight,
                 duration, venue, due_date, penalty) in database.load_assessments():
                course = self.find_course(code)
                if a_type == "Exam":
                    assessment = Exam(a_id, title, course, max_score, weight, duration, venue)
                else:
                    assessment = Coursework(a_id, title, course, max_score, weight,
                                            due_date, penalty)
                self.add_assessment(assessment)
            for result_id, student_id, assessment_id, raw_score in database.load_results():
                self.add_result(Result(result_id, self.find_student(student_id),
                                       self.find_assessment(assessment_id), raw_score))
        finally:
            self.__db = database

    def is_empty(self):
        return not (self.__students or self.__lecturers or self.__courses
                    or self.__assessments or self.__results)

    def close(self):
        if self.__db:
            self.__db.close()

    # SAMPLE DATA (loaded once, into an empty database)
    # Each record is a tuple, because this starting data never changes.
   
    SAMPLE_LECTURERS = (   # ID, first name, last name, email, department, specialisation
        ("LEC001", "Ahmed Jelil", "Conteh", "ahmed.conteh@example.com", "ICT", "Database Systems"),
        ("LEC002", "Alusine T", "Lavalie", "alusine.lavalie@example.com", "ICT", "Programming"),
        ("LEC003", "Amadu", "Kamara", "amadu.kamara@example.com", "ICT", "Web Design"),
        ("LEC004", "Lansana", "Kabba", "lansana.kabba@example.com", "ICT", "Multimedia"),
        ("LEC005", "Fatmata", "Sesay", "sesayfatmata71@gmail.com", "ICT", "Computer Networks"),
        ("LEC006", "Mohamed", "Bangura", "mohamedbangura508@gmail.com", "Mathematics",
         "Discrete Mathematics"),
        ("LEC007", "Hawa", "Koroma", "koromahawa214@gmail.com", "ICT", "Software Engineering"),
        ("LEC008", "Ibrahim", "Turay", "turayibrahim36@gmail.com", "ICT", "Cyber Security"),
        ("LEC009", "Christiana", "Cole", "christianacole82@gmail.com", "Business",
         "Business Communication"),
        ("LEC010", "Abdul", "Mansaray", "mansarayabdul119@gmail.com", "ICT", "Operating Systems"),
    )

    IT, SE, BIT = ("BSc Information Technology", "BSc Software Engineering",
                   "BSc Business Information Technology")
    SAMPLE_STUDENTS = (    # campus ID, first name, last name, email, programme, level
        # The group members: real campus IDs and emails (used with the lecturer's permission)
        ("905005535", "Alusine", "Fofanah", "fofanahalusine232@gmail.com", IT, 2),
        ("905005454", "Ibrahim Kabba", "Sumah", "ibrahimsumah389@gmail.com", IT, 2),
        ("905006231", "Jeneba", "Fambuleh", "jenebafambuleh10@gmail.com", IT, 2),
        ("905005409", "Khadijah Azizer", "Bangura", "bangurakhadijahazizer@gmail.com", IT, 2),
        ("905005795", "Isata", "Momoh", "isatamomoh@gmail.com", IT, 2),
        ("905005555", "Mariam", "Bangura", "banguramariamj@gmail.com", IT, 3),
        ("905005529", "Imran", "Khan", "imrankhan900@gmail.com", IT, 2),
        # Made-up students (the IDs and emails are not real)
        ("905004112", "Aminata", "Kamara", "kamaraaminata47@gmail.com", IT, 2),
        ("905004187", "Mohamed", "Sesay", "sesaymohamed221@gmail.com", SE, 2),
        ("905004233", "Fatmata", "Conteh", "fatmataconteh09@gmail.com", IT, 1),
        ("905004305", "Abdulai", "Koroma", "koromaabdulai88@gmail.com", BIT, 3),
        ("905004378", "Mariatu", "Turay", "mariatuturay15@gmail.com", IT, 2),
        ("905004421", "Sahr", "Kanu", "kanusahr302@gmail.com", SE, 1),
        ("905004496", "Kadiatu", "Jalloh", "jallohkadiatu61@gmail.com", BIT, 2),
        ("905004540", "Alhaji", "Mansaray", "alhajimansaray77@gmail.com", IT, 4),
        ("905004617", "Hawa", "Bah", "bahhawa430@gmail.com", IT, 2),
        ("905004682", "Foday", "Sankoh", "fodaysankoh12@gmail.com", SE, 3),
        ("905004759", "Isatu", "Kargbo", "kargboisatu95@gmail.com", IT, 1),
        ("905004803", "Tamba", "Lahai", "tambalahai240@gmail.com", BIT, 2),
        ("905004877", "Zainab", "Barrie", "barriezainab33@gmail.com", IT, 2),
        ("905004924", "Osman", "Dumbuya", "osmandumbuya506@gmail.com", SE, 2),
        ("905004988", "Christiana", "Williams", "williamschristiana18@gmail.com", BIT, 3),
        ("905005031", "Musa", "Kallon", "musakallon71@gmail.com", IT, 1),
        ("905005076", "Adama", "Samura", "samuraadama264@gmail.com", IT, 2),
        ("905005118", "Emmanuel", "Johnson", "emmanueljohnson55@gmail.com", SE, 4),
        ("905005162", "Mabinty", "Kamara", "kamaramabinty320@gmail.com", IT, 2),
        ("905005207", "Ishmael", "Koroma", "ishmaelkoroma03@gmail.com", BIT, 1),
        ("905005263", "Ramatu", "Sesay", "sesayramatu147@gmail.com", IT, 3),
        ("905005318", "Joseph", "Cole", "josephcole286@gmail.com", SE, 2),
        ("905005372", "Haja", "Fofanah", "fofanahhaja58@gmail.com", IT, 2),
        ("905005427", "Ibrahim", "Bangura", "ibrahimbangura412@gmail.com", IT, 1),
        ("905005481", "Marie", "Thomas", "mariethomas90@gmail.com", BIT, 2),
        ("905005592", "Saidu", "Conteh", "contehsaidu27@gmail.com", SE, 3),
        ("905005648", "Agnes", "Macauley", "agnesmacauley64@gmail.com", IT, 2),
        ("905005703", "Alimamy", "Turay", "turayalimamy319@gmail.com", IT, 1),
        ("905005861", "Fanta", "Kamara", "fantakamara72@gmail.com", BIT, 2),
        ("905005926", "Daniel", "Tucker", "danieltucker401@gmail.com", SE, 2),
        ("905006047", "Yeabu", "Jalloh", "jallohyeabu83@gmail.com", IT, 3),
        ("905006118", "Augustine", "Kanu", "augustinekanu256@gmail.com", IT, 2),
        ("905006302", "Nenneh", "Bah", "nennehbah19@gmail.com", BIT, 1),
        # Our sixth group member (added last, so nobody else's sample scores change)
        ("905006447", "Alfred", "Ndanema", "alfredndanema@gmail.com", IT, 2),
    )

    SAMPLE_COURSES = (     # code, title, credit hours, lecturer ID
        ("DCOMP101", "Introduction to Computing", 3, "LEC005"),
        ("DCOMP114", "Database Systems", 3, "LEC001"),
        ("DCOMP204", "Web Design", 3, "LEC003"),
        ("DCOMP215", "Operating Systems", 3, "LEC010"),
        ("PROG105", "Introduction to Python", 3, "LEC002"),
        ("PROG211", "Object Oriented Programming", 3, "LEC002"),
        ("NETW201", "Computer Networks", 3, "LEC005"),
        ("MATH112", "Discrete Mathematics", 3, "LEC006"),
        ("SENG301", "Software Engineering", 4, "LEC007"),
        ("MULT302", "Multimedia Technologies", 3, "LEC004"),
        ("CYBR310", "Cyber Security", 3, "LEC008"),
        ("BUSI120", "Business Communication", 2, "LEC009"),
    )

    # Exams:      ("Exam", ID, title, course, max score, weight %, minutes, venue)
    # Coursework: ("Coursework", ID, title, course, max score, weight %, due date, late penalty %)
    # The weights of each course's assessments add up to 100.
    SAMPLE_ASSESSMENTS = (
        ("Exam", "EXM001", "Database Final Exam", "DCOMP114", 100, 60, 120, "Hall A"),
        ("Coursework", "CW001", "Database Design Project", "DCOMP114", 50, 40, "2026-12-10", 0),
        ("Exam", "EXM002", "OOP Final Exam", "PROG211", 100, 60, 120, "Hall B"),
        ("Coursework", "CW002", "OOP Group Project", "PROG211", 50, 40, "2026-12-15", 0),
        ("Exam", "EXM003", "Web Design Final Exam", "DCOMP204", 100, 70, 90, "Lab 2"),
        ("Exam", "EXM004", "Multimedia Final Exam", "MULT302", 100, 70, 90, "Lab 3"),
        ("Coursework", "CW003", "Responsive Website Project", "DCOMP204", 50, 30, "2026-12-18", 0),
        ("Coursework", "CW004", "Animation Portfolio", "MULT302", 50, 30, "2027-01-08", 5),
        ("Exam", "EXM005", "Computing Fundamentals Exam", "DCOMP101", 100, 50, 90, "Auditorium"),
        ("Coursework", "CW005", "Computer Hardware Report", "DCOMP101", 40, 25, "2026-12-04", 0),
        ("Coursework", "CW006", "Spreadsheet Assignment", "DCOMP101", 40, 25, "2027-01-15", 0),
        ("Exam", "EXM006", "Python Programming Exam", "PROG105", 100, 50, 120, "Lab 1"),
        ("Coursework", "CW007", "Python Mini Project", "PROG105", 50, 30, "2026-12-11", 10),
        ("Coursework", "CW008", "Python Lab Exercises", "PROG105", 20, 20, "2026-11-30", 0),
        ("Exam", "EXM007", "Operating Systems Exam", "DCOMP215", 100, 60, 120, "Hall A"),
        ("Coursework", "CW009", "Linux Shell Assignment", "DCOMP215", 50, 40, "2027-01-20", 0),
        ("Exam", "EXM008", "Computer Networks Exam", "NETW201", 100, 50, 120, "Hall B"),
        ("Coursework", "CW010", "Network Design Project", "NETW201", 50, 30, "2027-01-22", 5),
        ("Coursework", "CW011", "Packet Tracer Lab", "NETW201", 20, 20, "2026-12-08", 0),
        ("Exam", "EXM009", "Discrete Mathematics Exam", "MATH112", 100, 60, 120, "Auditorium"),
        ("Coursework", "CW012", "Logic and Sets Test", "MATH112", 40, 20, "2026-12-03", 0),
        ("Coursework", "CW013", "Graph Theory Assignment", "MATH112", 40, 20, "2027-01-13", 0),
        ("Exam", "EXM010", "Software Engineering Exam", "SENG301", 100, 50, 120, "Hall A"),
        ("Coursework", "CW014", "Requirements Document", "SENG301", 50, 25, "2026-12-12", 0),
        ("Coursework", "CW015", "Team Software Project", "SENG301", 100, 25, "2027-02-05", 10),
        ("Exam", "EXM011", "Cyber Security Exam", "CYBR310", 100, 60, 90, "Lab 4"),
        ("Coursework", "CW016", "Security Audit Report", "CYBR310", 50, 40, "2027-01-29", 5),
        ("Exam", "EXM012", "Business Communication Exam", "BUSI120", 100, 50, 90, "Auditorium"),
        ("Coursework", "CW017", "Business Letter Portfolio", "BUSI120", 30, 25, "2026-12-09", 0),
        ("Coursework", "CW018", "Group Presentation", "BUSI120", 20, 25, "2027-01-27", 0),
    )

    # The first ten results (used in the README examples): result ID, student, assessment, score
    SAMPLE_FIRST_RESULTS = (
        ("RES001", "905005535", "EXM002", 78), ("RES002", "905005535", "CW002", 44),
        ("RES003", "905005454", "EXM002", 65), ("RES004", "905005454", "CW002", 41),
        ("RES005", "905006231", "EXM001", 72), ("RES006", "905006231", "CW001", 39),
        ("RES007", "905005409", "EXM003", 81), ("RES008", "905005409", "EXM001", 58),
        ("RES009", "905005795", "EXM004", 69), ("RES010", "905005795", "EXM003", 74),
    )

    def load_sample_data(self):
        """Fill the manager (and the database) with the sample records above."""
        for row in ExamManager.SAMPLE_LECTURERS:
            self.add_lecturer(Lecturer(*row))
        for row in ExamManager.SAMPLE_STUDENTS:
            self.add_student(Student(*row))
        for code, title, credit_hours, lecturer_id in ExamManager.SAMPLE_COURSES:
            self.add_course(Course(code, title, credit_hours, self.find_lecturer(lecturer_id)))
        for kind, a_id, title, code, max_score, weight, extra1, extra2 in \
                ExamManager.SAMPLE_ASSESSMENTS:
            course = self.find_course(code)
            if kind == "Exam":
                self.add_assessment(Exam(a_id, title, course, max_score, weight, extra1, extra2))
            else:
                self.add_assessment(Coursework(a_id, title, course, max_score, weight,
                                               extra1, extra2))
        for result_id, student_id, assessment_id, score in ExamManager.SAMPLE_FIRST_RESULTS:
            self.add_result(Result(result_id, self.find_student(student_id),
                                   self.find_assessment(assessment_id), score))
        self.__add_sample_scores()

    def __add_sample_scores(self):
        """Give every student 2 or 3 courses and a score for each assessment in them.
        A fixed random 'seed' makes the scores the same every time."""
        generator = random.Random(211)
        number = len(self.__results) + 1
        all_courses = self.get_all_courses()
        for student in self.get_all_students():
            ability = generator.randint(48, 88)          # how strong this student is (%)
            # sorted, so the order (and so every score) is the same on every computer
            taken = sorted({r.assessment.course
                            for r in self.get_results_for_student(student.person_id)},
                           key=lambda course: course.course_code)
            wanted = generator.choice((2, 3))
            others = [c for c in all_courses if c not in taken]
            courses = list(taken) + generator.sample(others, max(0, wanted - len(taken)))
            for course in courses:
                for assessment in self.get_all_assessments():
                    if assessment.course is not course:
                        continue
                    if any(r.assessment is assessment
                           for r in self.get_results_for_student(student.person_id)):
                        continue
                    percent = min(100, max(20, ability + generator.randint(-14, 12)))
                    score = round(assessment.max_score * percent / 100)
                    self.add_result(Result(f"RES{number:03d}", student, assessment, score))
                    number += 1


# TESTS: only run when this file is run directly (py manager.py)
if __name__ == "__main__":
    manager = ExamManager()
    manager.load_sample_data()

    print("########## DISPLAY ##########")
    manager.display_all(limit=3)

    print("\n########## ADD ##########")
    new_student = Student("905001234", "Mariama", "Jalloh", "mariama.jalloh@example.com",
                          "BSc Information Technology", 1)
    manager.add_student(new_student)
    print("Added:", manager.find_student("905001234"))

    print("\n########## UPDATE ##########")
    manager.update_student("905001234", level=2, email="m.jalloh@example.com")
    print(manager.find_student("905001234").display_info())
    manager.update_result("RES003", 70)
    print("Updated:", manager.find_result("RES003"))

    print("\n########## DELETE ##########")
    manager.delete_student("905001234")
    print("Students left:", len(manager.get_all_students()),
          "| 905001234 still there:", manager.find_student("905001234") is not None)

    print("\n########## REPORT ##########")
    print("Alusine Fofanah's PROG211 total:",
          manager.get_course_total("905005535", "PROG211"), "/ 100")

    print("\n########## RULES BLOCK BAD ACTIONS ##########")
    try:
        manager.add_student(Student("905005535", "Copy", "Cat", "copy@example.com", "IT", 1))
    except ValueError as error:
        print("Error:", error)

    try:
        manager.delete_student("905005535")          # he still has results
    except ValueError as error:
        print("Error:", error)

    try:
        manager.update_student("905005454", level=3, email="not-an-email")
    except ValueError as error:
        print("Error:", error)
    print("905005454 level after the failed update:", manager.find_student("905005454").level)

    try:
        manager.update_student("905005454", person_id="905009999")   # read-only
    except ValueError as error:
        print("Error:", error)

    try:
        manager.add_result(Result("RES999", manager.find_student("905005535"),
                                  manager.find_assessment("EXM002"), 90))
    except ValueError as error:
        print("Error:", error)

    try:
        manager.delete_lecturer("LEC001")            # still teaches DCOMP114
    except ValueError as error:
        print("Error:", error)