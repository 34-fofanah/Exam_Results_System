# models.py - Digital Exam & Results Management System
# All the domain classes (OOP part of the project).

from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal, ROUND_HALF_UP


# Person, Student, Lecturer

class Person(ABC):
    """Abstract parent class for every person in the system."""

    # Class attribute: ONE value shared by all Person objects
    total_people = 0

    def __init__(self, person_id, first_name, last_name, email):
        # The ID is set once here. It has no setter, so it can't be changed later.
        person_id = str(person_id).strip().upper()
        if not person_id:
            raise ValueError("ID cannot be empty.")
        self.__person_id = person_id

        # These lines use the setters below, so the values are checked
        self.first_name = first_name
        self.last_name = last_name
        self.email = email

        Person.total_people += 1

    # ---------- Getters and setters (encapsulation) ----------
    @property
    def person_id(self):
        return self.__person_id

    @property
    def first_name(self):
        return self.__first_name

    @first_name.setter
    def first_name(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("First name cannot be empty.")
        self.__first_name = value

    @property
    def last_name(self):
        return self.__last_name

    @last_name.setter
    def last_name(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Last name cannot be empty.")
        self.__last_name = value

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, value):
        value = str(value).strip().lower()
        if not Person.is_valid_email(value):
            raise ValueError(f"'{value}' is not a valid email address.")
        self.__email = value

    @property
    def full_name(self):
        return f"{self.__first_name} {self.__last_name}"

    # ---------- Static method ----------
    @staticmethod
    def is_valid_email(email):
        """Return True if the email has one @ and a dot in the part after it."""
        if email.count("@") != 1:
            return False
        name, domain = email.split("@")
        return (len(name) > 0 and "." in domain
                and not domain.startswith(".") and not domain.endswith("."))

    # ---------- Class method ----------
    @classmethod
    def get_total_people(cls):
        return cls.total_people

    # ---------- Abstract methods: every child class MUST write these ----------
    @abstractmethod
    def get_role(self):
        pass

    @abstractmethod
    def display_info(self):
        # Shared part. Child classes add their own details on top of this.
        return f"ID: {self.person_id}\nName: {self.full_name}\nEmail: {self.email}"

    def __str__(self):
        return f"{self.get_role()}: {self.full_name} ({self.person_id})"


class Student(Person):
    """A student. Inherits from Person (single inheritance)."""

    # Class attribute: counts Student objects only
    total_students = 0

    def __init__(self, person_id, first_name, last_name, email, programme, level):
        # 1. Send the shared details up to Person's __init__
        super().__init__(person_id, first_name, last_name, email)
        # 2. Then add what only a Student has (through the setters below)
        self.programme = programme
        self.level = level
        Student.total_students += 1

    @property
    def programme(self):
        return self.__programme

    @programme.setter
    def programme(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Programme cannot be empty.")
        self.__programme = value

    @property
    def level(self):
        return self.__level

    @level.setter
    def level(self, value):
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError("Level must be a whole number.")
        if value < 1 or value > 4:
            raise ValueError("Level must be between 1 and 4.")
        self.__level = value

    @classmethod
    def get_total_students(cls):
        return cls.total_students

    # ---------- Overriding the abstract methods from Person ----------
    def get_role(self):
        return "Student"

    def display_info(self):
        # super().display_info() gives us ID, name and email from Person
        return (super().display_info()
                + f"\nProgramme: {self.programme}\nLevel: {self.level}")


class Lecturer(Person):
    """A lecturer. Person -> Student and Person -> Lecturer = hierarchical inheritance."""

    # Class attribute: counts Lecturer objects only
    total_lecturers = 0

    def __init__(self, person_id, first_name, last_name, email, department, specialisation):
        super().__init__(person_id, first_name, last_name, email)
        self.department = department
        self.specialisation = specialisation
        Lecturer.total_lecturers += 1

    @property
    def department(self):
        return self.__department

    @department.setter
    def department(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Department cannot be empty.")
        self.__department = value

    @property
    def specialisation(self):
        return self.__specialisation

    @specialisation.setter
    def specialisation(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Specialisation cannot be empty.")
        self.__specialisation = value

    @classmethod
    def get_total_lecturers(cls):
        return cls.total_lecturers

    # ---------- Overriding the abstract methods from Person ----------
    def get_role(self):
        return "Lecturer"

    def display_info(self):
        return (super().display_info()
                + f"\nDepartment: {self.department}\nSpecialisation: {self.specialisation}")


# Course, Assessment, Exam, Coursework

class Course:
    """A course (module), for example PROG211 or DCOMP114. A Lecturer can be assigned to it."""

    total_courses = 0

    def __init__(self, course_code, title, credit_hours, lecturer=None):
        # Spaces are removed, so "DCOMP 114" is stored as "DCOMP114"
        course_code = str(course_code).replace(" ", "").upper()
        if not Course.is_valid_code(course_code):
            raise ValueError(f"'{course_code}' is not a valid course code. A course code is "
                             "2 to 6 letters followed by 3 digits, e.g. PROG211, DCOMP114 "
                             "or DTECHT102.")
        self.__course_code = course_code
        self.title = title
        self.credit_hours = credit_hours
        self.__lecturer = None
        if lecturer is not None:
            self.assign_lecturer(lecturer)
        Course.total_courses += 1

    @property
    def course_code(self):
        return self.__course_code

    @property
    def title(self):
        return self.__title

    @title.setter
    def title(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Course title cannot be empty.")
        self.__title = value

    @property
    def credit_hours(self):
        return self.__credit_hours

    @credit_hours.setter
    def credit_hours(self, value):
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError("Credit hours must be a whole number.")
        if value < 1 or value > 10:
            raise ValueError("Credit hours must be between 1 and 10.")
        self.__credit_hours = value

    @property
    def lecturer(self):
        return self.__lecturer

    # ---------- Object interaction: a Course holds a Lecturer object ----------
    def assign_lecturer(self, lecturer):
        if not isinstance(lecturer, Lecturer):
            raise TypeError("Only a Lecturer object can be assigned to a course.")
        self.__lecturer = lecturer

    def remove_lecturer(self):
        self.__lecturer = None

    @staticmethod
    def is_valid_code(code):
        """Return True for 2 to 6 letters followed by 3 digits, e.g. PROG211 or DTECHT102."""
        letters, digits = code[:-3], code[-3:]
        return 2 <= len(letters) <= 6 and letters.isalpha() and digits.isdigit()

    @classmethod
    def get_total_courses(cls):
        return cls.total_courses

    def display_info(self):
        lecturer_name = self.lecturer.full_name if self.lecturer else "Not assigned"
        return (f"Course: {self.course_code} - {self.title}\n"
                f"Credit hours: {self.credit_hours}\nLecturer: {lecturer_name}")

    def __str__(self):
        return f"{self.course_code} - {self.title}"


class Assessment(ABC):
    """Abstract parent class for Exam and Coursework."""

    total_assessments = 0

    def __init__(self, assessment_id, title, course, max_score, weight):
        assessment_id = str(assessment_id).strip().upper()
        if not assessment_id:
            raise ValueError("Assessment ID cannot be empty.")
        if not isinstance(course, Course):
            raise TypeError("An assessment must belong to a Course object.")
        self.__assessment_id = assessment_id
        self.__course = course
        self.title = title
        self.max_score = max_score
        self.weight = weight
        Assessment.total_assessments += 1

    @property
    def assessment_id(self):
        return self.__assessment_id

    @property
    def course(self):
        return self.__course

    @property
    def title(self):
        return self.__title

    @title.setter
    def title(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Assessment title cannot be empty.")
        self.__title = value

    @property
    def max_score(self):
        return self.__max_score

    @max_score.setter
    def max_score(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Maximum score must be a number.")
        if value <= 0:
            raise ValueError("Maximum score must be greater than 0.")
        self.__max_score = value

    @property
    def weight(self):
        return self.__weight

    @weight.setter
    def weight(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Weight must be a number.")
        if value <= 0 or value > 100:
            raise ValueError("Weight must be between 1 and 100 (percent).")
        self.__weight = value

    @classmethod
    def get_total_assessments(cls):
        return cls.total_assessments

    # ---------- Abstract methods: Exam and Coursework MUST write these ----------
    @abstractmethod
    def calculate_weighted_score(self, raw_score):
        pass

    @abstractmethod
    def get_type(self):
        pass

    @staticmethod
    def round_score(value):
        """Round to 2 decimal places with halves going up (23.125 -> 23.13).
        PostgreSQL's ROUND() works the same way, so the app and the database
        always give the same totals. (Python's own round() gives 23.12.)"""
        # First remove the tiny float error (14.374999999999998 is really 14.375)
        exact = Decimal(str(value)).quantize(Decimal("0.000000001"))
        return float(exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    def display_info(self):
        return (f"{self.get_type()}: {self.assessment_id} - {self.title}\n"
                f"Course: {self.course}\nMax score: {self.max_score:g}\n"
                f"Weight: {self.weight:g}%")

    def __str__(self):
        return f"{self.get_type()} {self.assessment_id} - {self.title}"


class Exam(Assessment):
    """An exam. Overrides calculate_weighted_score (polymorphism)."""

    def __init__(self, assessment_id, title, course, max_score, weight,
                 duration_minutes, venue):
        super().__init__(assessment_id, title, course, max_score, weight)
        self.duration_minutes = duration_minutes
        self.venue = venue

    @property
    def duration_minutes(self):
        return self.__duration_minutes

    @duration_minutes.setter
    def duration_minutes(self, value):
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError("Duration must be a whole number of minutes.")
        if value <= 0:
            raise ValueError("Duration must be greater than 0 minutes.")
        self.__duration_minutes = value

    @property
    def venue(self):
        return self.__venue

    @venue.setter
    def venue(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Venue cannot be empty.")
        self.__venue = value

    def calculate_weighted_score(self, raw_score):
        # Exam: a simple share of the weight
        return Assessment.round_score(raw_score / self.max_score * self.weight)

    def get_type(self):
        return "Exam"

    def display_info(self):
        return (super().display_info()
                + f"\nDuration: {self.duration_minutes} minutes\nVenue: {self.venue}")


class Coursework(Assessment):
    """Coursework. Same method name as Exam, but takes off a late penalty."""

    def __init__(self, assessment_id, title, course, max_score, weight,
                 due_date, late_penalty=0):
        super().__init__(assessment_id, title, course, max_score, weight)
        self.due_date = due_date
        self.late_penalty = late_penalty

    @property
    def due_date(self):
        return self.__due_date

    @due_date.setter
    def due_date(self, value):
        # Accepts a date object or text like "2026-12-15"
        if isinstance(value, date):
            self.__due_date = value
            return
        try:
            self.__due_date = date.fromisoformat(str(value).strip())
        except ValueError:
            raise ValueError("Due date must be written as YYYY-MM-DD, e.g. 2026-12-15.")

    @property
    def late_penalty(self):
        return self.__late_penalty

    @late_penalty.setter
    def late_penalty(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Late penalty must be a number.")
        if value < 0 or value > 100:
            raise ValueError("Late penalty must be between 0 and 100 (percent).")
        self.__late_penalty = value

    def calculate_weighted_score(self, raw_score):
        # Coursework: same as Exam, then the late penalty is taken off
        score = raw_score / self.max_score * self.weight
        return Assessment.round_score(score * (1 - self.late_penalty / 100))

    def get_type(self):
        return "Coursework"

    def display_info(self):
        return (super().display_info()
                + f"\nDue date: {self.due_date}\nLate penalty: {self.late_penalty:g}%")


# Result

class Result:
    """Links a Student to an Assessment and stores the score."""

    total_results = 0

    def __init__(self, result_id, student, assessment, raw_score):
        result_id = str(result_id).strip().upper()
        if not result_id:
            raise ValueError("Result ID cannot be empty.")
        if not isinstance(student, Student):
            raise TypeError("A result must belong to a Student object.")
        if not isinstance(assessment, Assessment):
            raise TypeError("A result must belong to an Exam or Coursework object.")
        self.__result_id = result_id
        self.__student = student
        self.__assessment = assessment
        self.raw_score = raw_score     # set last: the check needs the assessment
        Result.total_results += 1

    @property
    def result_id(self):
        return self.__result_id

    @property
    def student(self):
        return self.__student

    @property
    def assessment(self):
        return self.__assessment

    @property
    def raw_score(self):
        return self.__raw_score

    @raw_score.setter
    def raw_score(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError("Score must be a number.")
        if not Result.is_valid_score(value, self.__assessment.max_score):
            raise ValueError(f"Score must be between 0 and {self.__assessment.max_score:g}.")
        self.__raw_score = value

    @property
    def percentage(self):
        return round(self.raw_score / self.assessment.max_score * 100, 2)

    @property
    def weighted_score(self):
        # Polymorphism: Python runs the Exam OR Coursework version automatically
        return self.assessment.calculate_weighted_score(self.raw_score)

    @staticmethod
    def is_valid_score(score, max_score):
        return 0 <= score <= max_score

    @classmethod
    def get_total_results(cls):
        return cls.total_results

    def to_tuple(self):
        """An immutable copy of the result, ready to save to the database."""
        return (self.result_id, self.student.person_id,
                self.assessment.assessment_id, self.raw_score)

    def display_info(self):
        return (f"Result {self.result_id}\nStudent: {self.student.full_name}\n"
                f"Assessment: {self.assessment}\n"
                f"Score: {self.raw_score:g} / {self.assessment.max_score:g} "
                f"({self.percentage:g}%)\nWeighted score: {self.weighted_score:g}")

    def __str__(self):
        return f"{self.result_id}: {self.student.full_name} - {self.raw_score:g}"



# TESTS: only run when this file is run directly (py models.py)
if __name__ == "__main__":
    print("----- People -----")
    s1 = Student("905005454", "Ibrahim Kabba", "Sumah", "IbrahimSumah389@Gmail.com",
                 "BSc Information Technology", 2)
    l1 = Lecturer("lec002", "Alusine T", "Lavalie", "alusine.lavalie@example.com",
                  "ICT", "Programming")
    print(s1)
    print(l1)
    print(l1.display_info())

    print("\n----- Course -----")
    c1 = Course("prog 211", "Object Oriented Programming", 3)
    c1.assign_lecturer(l1)
    print(c1.display_info())

    print("\n----- Assessments -----")
    e1 = Exam("EXM002", "OOP Final Exam", c1, 100, 60, 120, "Hall B")
    w1 = Coursework("CW002", "OOP Group Project", c1, 50, 40, "2026-12-15", late_penalty=10)
    print(e1.display_info())
    print(w1.display_info())

    print("\n----- Results (polymorphism) -----")
    r1 = Result("res001", s1, e1, 75)
    r2 = Result("res002", s1, w1, 40)
    for result in [r1, r2]:
        print(result.display_info())
        print()
    print("As a tuple:", r1.to_tuple())

    print("\n----- Counters (class methods) -----")
    print("People:", Person.get_total_people(),
          "| Students:", Student.get_total_students(),
          "| Lecturers:", Lecturer.get_total_lecturers())
    print("Courses:", Course.get_total_courses(),
          "| Assessments:", Assessment.get_total_assessments(),
          "| Results:", Result.get_total_results())

    print("\n----- Encapsulation blocks bad data -----")
    try:
        s1.level = 7                                  # level must be 1 to 4
    except ValueError as error:
        print("Error:", error)

    try:
        s1.person_id = "STU999"                       # ID is read-only
    except AttributeError as error:
        print("Error:", error)

    try:
        Course("PROG21", "Bad code", 3)               # only 2 digits
    except ValueError as error:
        print("Error:", error)

    try:
        Result("RES003", s1, w1, 80)                  # coursework is out of 50
    except ValueError as error:
        print("Error:", error)

    try:
        Person("P001", "Test", "User", "test@mail.com")   # abstract class
    except TypeError as error:
        print("Error:", error)
