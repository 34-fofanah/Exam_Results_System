# Digital Exam & Results Management System

A desktop application that records students, lecturers, courses, exams, coursework and results. Students can view and print their own result slips. It is built with **Python**, **PyQt6** and **PostgreSQL**.

> **Group project for two modules:**
> - **PROG211 Object-Oriented Programming 1**: the application (frontend and OOP logic)
> - **DCOMP114 Database Systems**: the PostgreSQL database (backend)
>
---

## Table of contents

1. [About the project](#1-about-the-project)
2. [Group members](#2-group-members)
3. [Features](#3-features)
4. [Technology stack and why we chose it](#4-technology-stack-and-why-we-chose-it)
5. [Project structure](#5-project-structure)
6. [Installation and setup](#6-installation-and-setup)
7. [How to use the app](#7-how-to-use-the-app)
8. [Sample input and output](#8-sample-input-and-output)
9. [OOP concepts applied (PROG211)](#9-oop-concepts-applied-prog211)
10. [Database design (DCOMP114)](#10-database-design-dcomp114)
11. [Digital Public Goods (DPG) alignment](#11-digital-public-goods-dpg-alignment)
12. [Accessibility](#12-accessibility)
13. [License](#13-license)
14. [Screenshots](#14-screenshots)
15. [Troubleshooting](#14-troubleshooting)


---

## 1. About the project

Many schools still record exam marks on paper or in scattered spreadsheets. Marks get lost, totals are calculated by hand, and students have to queue at the exam office to see their results.

This system keeps every exam and results record in one safe place:

- **Students and lecturers** are registered once and reused everywhere.
- **Courses** are linked to the lecturer who teaches them.
- **Assessments** are either an **Exam** (with a duration and venue) or **Coursework** (with a due date and late penalty).
- **Results** link a student to an assessment. The app calculates the percentage and the **weighted score** automatically, using the right rule for exams and for coursework.
- **Four kinds of user** log in: the exam office (Admin and Staff) manages the records, lecturers view their own courses, and students view and print their own results.
- Everything is **saved in PostgreSQL**. The database also protects the data with keys, rules and triggers.

The project solves a real problem in the **education** domain, one of the domains listed in the PROG211 brief, and supports **UN Sustainable Development Goal 4: Quality Education**.

---

## 2. Group members

- Alusine Fofanah
- Ibrahim Kabba Sumah
- Jeneba Fambuleh
- Khadijah Azizer Bangura
- Isata Momoh
- Alfred Ndanema

The whole group designed, built and tested the system together, and every member can explain every part of it.

**Lecturers:** Mr. Alusine T Lavalie (PROG211) and Mr. Ahmed Jelil Conteh (DCOMP114)


---

## 3. Features

**Accounts and roles**

| Role | What they can do |
| --- | --- |
| **Admin** | Everything, including the **Database** page, plus the **Accounts** page (create accounts, reset passwords, delete users) and the **Institution** settings (school name, academic year, logo) |
| **Staff** | Add, update and delete all records (exam office staff), and open the **Database** page |
| **Lecturer** | **View only**: their own courses, assessments, students and results, which they can search, print and export |
| **Student** | **My Results** only: their own results, course totals and average, with a printable **result slip** |

- **Checked sign-up.** Students sign up with their **campus ID** and lecturers with their **staff ID**, and the email must match the school's record. Nobody can sign up as someone else, and each record can have only one account. The first account becomes the **Admin**.
- **Secure passwords.** Only a salted PBKDF2-SHA256 hash is stored, never the password itself. An account is locked for 30 seconds after 5 wrong passwords.
- **Log in screen.** The university logo in the centre, a username box and a password box with an **eye** button to show or hide the password, **Remember me** (keeps only the username on that computer, never the password), **Forgot Password?** (explains that the Admin resets passwords), and a **light/dark** switch in the corner.

**Records (CRUD)**

- **Five record pages:** Students, Lecturers, Courses, Assessments and Results. Each page has a **form** to add and update records, a **table** to display them, and **Add, Update, Delete and Clear** buttons that save straight to PostgreSQL.
- **Search by name or ID** on every page. Results filter as you type, and **Enter** opens the first match. **Quick find** (`Ctrl+K`) jumps to any record from anywhere.
- **Input checking.** Wrong data, such as a bad email, a level of 7, a score above the maximum or course weights over 100%, is refused with a clear message.
- **Safety rules.** A record can't be deleted while others depend on it, and a student can only have one result per assessment.

**Results and reports**

- **Automatic calculations:** percentage, weighted score, each student's total per course and their average.
- **Dashboard:** a greeting with today's date, summary cards, a bar chart of the average score per course, the top students and a **Recent activity** list (for example *Score changed · Alusine Fofanah · CW002 · 42 → 41 · 5 min ago*), read from the database's change history.
- **Student Report and My Results:** every result, course totals and the average for one student.
- **Printing.** A **result slip** with the university logo, and a **Print** button on every table. Each can be printed with a preview or **saved as PDF**.
- **Export to CSV** from every table and report.

**Database page (Admin and Staff)**

- Shows the PostgreSQL features working inside the app: the **course summary** from the view `v_course_summary`, the **top 10 students** worked out by the function `fn_student_average()`, and the **change history** of results written automatically by the trigger `results_audit_log`.
- Change a score on the Results page and it appears in the change history straight away, with the old and new score.

**A professional feel**

- A **splash screen** with the logo and a progress bar while the app connects to the database and loads the records.
- **Pop-up notifications** in the bottom-right corner (*Student added*, *Result updated*) that fade away after a few seconds.
- Clean **line icons** that we drew ourselves (SVG), coloured to match the theme.

**Settings**

- **Everyone** can change their **profile picture**, name, email and password, and choose a **dark or light theme**, an **accent colour** and **larger text**.
- **The Admin** can set the school name, faculty, academic year, semester, the note printed on slips and the **logo**. The logo appears on the login screen, in the sidebar and on every printout.

**Sample data:** 41 students (including the six group members' real campus IDs, used with the lecturer's permission), 10 lecturers, 12 courses, 30 assessments and 253 results. It is loaded automatically the first time the app starts.

---

## 4. Technology stack and why we chose it

| Layer | Technology | What it does in this project | Why we chose it |
| --- | --- | --- | --- |
| Programming language | **Python 3.10+** (tested on 3.14) | All the classes, rules and calculations | Required by the brief. Its syntax is simple and readable, it supports every OOP feature we need (classes, `@property`, `abc`, `super()`), and it is free on every operating system. |
| GUI | **PyQt6 6.4+** | Windows, forms, tables, dialogs, printing and PDF export | The brief requires **PyQt6 exclusively**. It is a mature toolkit that includes ready-made tables, form fields, style sheets, keyboard shortcuts, accessibility names and print support (`QtPrintSupport`), so we did not need any other GUI library. |
| Database | **PostgreSQL** (tested on 18) | Stores every record permanently, and checks the data with keys, rules and triggers | Required by both briefs. It is free, open source and reliable, and it supports everything the Database Systems brief asks for: views, indexes, functions, stored procedures, triggers and transactions. |
| Database driver | **psycopg2-binary 2.9+** | Connects Python to PostgreSQL and runs the SQL | The PROG211 brief names psycopg2 or SQLAlchemy. We chose psycopg2 because we write the SQL ourselves, which shows the database skills from DCOMP114. It supports parameterised queries, which protect against SQL injection, and the `-binary` version installs with one `pip` command and no compiler. |
| Password security | Python's **`hashlib`** (PBKDF2-SHA256) and **`hmac`** | Hashing and checking passwords | Part of Python's standard library, so nothing extra to install. PBKDF2 is a standard, slow-by-design algorithm that makes stolen hashes hard to crack. |
| Settings file | Python's **`configparser`** with `db_config.ini` | Keeps each member's database password out of the code | Part of the standard library. Each member uses their own password, and the file is never uploaded to GitHub. |
| Database tool | **pgAdmin 4** | Viewing tables and running the SQL scripts and queries | Comes free with PostgreSQL and is used in the DCOMP114 presentation. |
| Code editor | **Visual Studio Code** | Writing and running the code | Free and light. It has a built-in terminal and Git support. |
| Version control | **Git and GitHub** | Sharing the code and submitting the project | Required by both briefs. It keeps the full history of every change, and the lecturers can be added as collaborators. |

Every tool in the stack is **free and open source**. That keeps the project accessible and is part of meeting the DPG standard.

---

## 5. Project structure

```
Exam_Results_System/
├── models.py               # Domain classes: Person, Student, Lecturer, Course,
│                           #   Assessment, Exam, Coursework, Result
├── manager.py              # ExamManager: dictionaries and a list + Add, Update, Delete, Display
├── auth.py                 # Accounts and permissions: User, Scope classes, AuthService
├── settings.py             # AppSettings: school name, academic year, logo
├── database.py             # Database: the only file that talks to PostgreSQL
├── main.py                 # PyQt6 GUI: login, dashboard, record pages, reports, settings
├── schema.sql              # PostgreSQL tables, keys and constraints
├── database/               # DCOMP114 Database Systems work
│   ├── functions.sql       #   functions and stored procedures
│   ├── views.sql           #   views
│   ├── indexes.sql         #   indexes
│   ├── triggers.sql        #   triggers and the results_audit table
│   ├── sample_data.sql     #   realistic sample data (INSERT statements)
│   ├── queries.sql         #   the SQL queries for the presentation
│   ├── transactions.sql    #   BEGIN / COMMIT / ROLLBACK / SAVEPOINT demos
│   ├── physical_model.png  #   the physical model diagram
│   ├── testing_results.md  #   database testing results
│   └── README.md           #   README for the database part
├── assets/
│   └── limkokwing_logo.png # University logo (login screen, sidebar, printouts)
├── requirements.txt        # Python packages to install
├── db_config.example.ini   # Template for your database settings
├── .gitignore              # Keeps passwords and cache files off GitHub
├── LICENSE                 # MIT License
└── README.md               # This file
```

**How the parts work together:**

```
main.py  (GUI)  ──►  manager.py  (ExamManager)  ──►  database.py  (Database)  ──►  PostgreSQL
   │                      │                              ▲                         (tables, views,
   │                      ▼                              │                          functions,
   │                 models.py  (the classes)            │                          triggers)
   ├──────────►  auth.py  (User, Scope, AuthService)  ───┤
   └──────────►  settings.py  (AppSettings)  ────────────┘
```

The GUI never writes SQL or changes data directly. It calls `ExamManager`, which checks the rules, updates the objects in memory and asks `Database` to save the change.

---

## 6. Installation and setup

### Step 1: Install the software

- **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/). On Windows, tick **"Add python.exe to PATH"** during installation.
- **PostgreSQL** (pgAdmin is included) from [postgresql.org](https://www.postgresql.org/download/). **Remember the password** you choose during installation.
- **Git** from [git-scm.com](https://git-scm.com/downloads).

### Step 2: Get the code

```bash
git clone https://github.com/34-fofanah/Exam_Results_System.git
cd Exam_Results_System
```

### Step 3: Install the Python packages

```bash
pip install -r requirements.txt
```

> **Windows tip:** if `pip` or `python` is "not recognized", use `py` instead: `py -m pip install -r requirements.txt`, `py main.py`.

### Step 4: Add your database settings

1. Make a copy of `db_config.example.ini` and name the copy **`db_config.ini`**.
2. Open `db_config.ini` and replace `YOUR_PASSWORD_HERE` with your PostgreSQL password.

```ini
[postgresql]
host = localhost
port = 5432
database = exam_results_db
user = postgres
password = YOUR_PASSWORD_HERE
```

`db_config.ini` is listed in `.gitignore`, so **your password is never uploaded to GitHub**.

### Step 5: Check the database connection

```bash
python database.py
```

Expected output on a new computer:

```
Connected to PostgreSQL and the tables are ready.
Students in the database: 0
Results in the database: 0
User accounts: 0
```

The `exam_results_db` database is **created automatically**. So are its tables, views, functions, procedures, indexes and triggers: the app runs `schema.sql` and the files in `database/` every time it starts. All of them are safe to run again.

### Step 6: Run the app

```bash
python main.py
```

On the first run, the empty database is filled with the sample data, and the status bar shows **"Connected to PostgreSQL. Sample data was added to the database."**

The app opens on **Create your account**. The first account becomes the **Admin**. After that, new users sign up as **Student** or **Lecturer**, or the Admin creates their accounts.

### Setting up the database by hand (optional, for DCOMP114)

To build the database in pgAdmin instead, open the Query Tool on an empty `exam_results_db`. Then run these files in this order: `schema.sql`, `database/functions.sql`, `database/views.sql`, `database/indexes.sql`, `database/triggers.sql`, `database/sample_data.sql`.

---

## 7. How to use the app

### Logging in

- **First account (Admin):** fill in *Full name*, *Username*, *Email*, *Password* and *Confirm password*, then click **Create account**. The checklist under the password turns green as each rule is met (8+ characters, a letter, a number).
- **Students:** click **Create an account**, choose **Student**, and enter your **campus ID** (for example `905005795`) and the **email the school has for you**. Then choose a username and password.
- **Lecturers:** the same, choosing **Lecturer** and entering your **staff ID** (for example `LEC002`).
- **Accounts made by the Admin:** log in with the username and starting password the Admin gives you, then change the password on the **Settings** page.
- **After that:** type your username **or** email and your password, then press **Enter** or click **Log in**. Tick **Show password** to check what you typed.
- **Log out** with the button at the bottom of the sidebar.

### Moving around

Use the **sidebar menu** on the left to move between pages (or press `Ctrl+1`, `Ctrl+2`, …). The menu only shows the pages your role can use.

- **Dashboard** shows the totals, the average score per course, the top students and the latest results.
- **Students, Lecturers, Courses, Assessments and Results** each have a **form** on the left and a **searchable table** on the right.
- **Student Report** shows everything about one student. Choose the student at the top, then click **Print slip**, **Save as PDF** or **Export CSV**.
- **My Results** (students) shows your own results, course totals and average, with the same **Print slip** and **Save as PDF** buttons.
- **Database** (Admin and Staff) shows the course summary, the top students and the change history read straight from PostgreSQL. Click **Refresh** to read it again.
- **Accounts** (Admin) lists every account. Choose a **role**; for a student or lecturer, choose their **record** and the name and email fill in automatically. Add a starting password and click **Add**. To reset a password, click the account, type a new password and click **Update**.
- **Settings** has your profile (click **Upload photo**), password, appearance and, for the Admin, the institution details and **Upload logo**.
- **Lecturers** see a **View only** badge: there is no form, but they can search, print and export.

On the record pages:

| To… | Do this |
| --- | --- |
| **Add** a record | Fill in the form and click **Add**. |
| **Update** a record | Click its row in the table, change the form, then click **Update**. |
| **Delete** a record | Click its row, click **Delete**, then confirm with **Yes**. |
| **Start again** | Click **Clear** to empty the form. |

Notes:

- When a row is selected, fields that must not change (such as IDs) are locked and greyed out.
- On the **Assessments** tab, choosing **Exam** shows *Duration* and *Venue*; choosing **Coursework** shows *Due date* and *Late penalty*.
- On the **Results** page, the app shows the score, percentage and weighted score for every result.
- Type a **name or ID** in the search box above a table to filter it, and press **Enter** to open the first match. Use the **in** drop-down to search **All columns** instead. **Export CSV** saves the rows currently shown.
- On the **Results** page you can search by **student name or student ID** to see all of one student's results.
- Use **Quick find** at the top (`Ctrl+K`) to jump straight to any student, lecturer, course or assessment by name or ID.
- The badge at the top right shows **Connected to PostgreSQL** (green) or **Offline** (amber).
- The **status bar** at the bottom shows what just happened and how many records exist.
- **Print** above any table outputs the rows currently shown (after searching), to a printer or as a PDF.

---

## 8. Sample input and output

### 8.1 Adding a result in the GUI

**Input** (Results page):

| Field | Value entered |
| --- | --- |
| Result ID | `RES011` |
| Student | Jeneba Fambuleh (905006231) |
| Assessment | CW002 - OOP Group Project (out of 50) |
| Score | `45` |

**Output** (new row in the Results table):

| ID | Student | Assessment | Score | Percentage | Weighted score |
| --- | --- | --- | --- | --- | --- |
| RES011 | Jeneba Fambuleh | CW002 - OOP Group Project | 45 / 50 | 90% | 36 |

The weighted score is 45 ÷ 50 × 40% (the coursework's weight) = **36**.

### 8.2 Invalid input is refused

| Input | Message shown |
| --- | --- |
| A score of `60` for CW002 (out of 50) | `Score must be between 0 and 50.` |
| A new student with ID `905005535` (already used) | `The ID 905005535 is already in use.` |
| Email `aminata.com` | `'aminata.com' is not a valid email address.` |
| Level `7` | `Level must be between 1 and 4.` |
| Course code `PROG21` | `'PROG21' is not a valid course code. A course code is 2 to 6 letters followed by 3 digits, e.g. PROG211, DCOMP114 or DTECHT102.` |
| Deleting a student who has results | `Alusine Fofanah still has results. Delete those results first.` |
| A 20% exam added to PROG211 (its assessments already add up to 100%) | `The weights for PROG211 would add up to 120% (the most is 100%). PROG211 already has 100% assigned.` |

### 8.3 Polymorphism: the same method, two calculations

**Input:**

```python
from models import Student, Lecturer, Course, Exam, Coursework, Result

lecturer = Lecturer("LEC002", "Alusine T", "Lavalie", "alusine.lavalie@example.com", "ICT", "Programming")
student  = Student("905005454", "Ibrahim Kabba", "Sumah", "ibrahimsumah389@gmail.com", "BSc Information Technology", 2)
course   = Course("PROG 211", "Object Oriented Programming", 3, lecturer)

exam       = Exam("EXM002", "OOP Final Exam", course, 100, 60, 120, "Hall B")
coursework = Coursework("CW002", "OOP Group Project", course, 50, 40, "2026-12-15", late_penalty=10)

for result in [Result("RES001", student, exam, 75), Result("RES002", student, coursework, 40)]:
    print(result.display_info())
```

**Output:**

```
Result RES001
Student: Ibrahim Kabba Sumah
Assessment: Exam EXM002 - OOP Final Exam
Score: 75 / 100 (75%)
Weighted score: 45
Result RES002
Student: Ibrahim Kabba Sumah
Assessment: Coursework CW002 - OOP Group Project
Score: 40 / 50 (80%)
Weighted score: 28.8
```

`Result` calls `calculate_weighted_score()` without knowing the assessment type. The exam gives 75 ÷ 100 × 60 = **45**. The coursework gives 40 ÷ 50 × 40 = 32, minus the 10% late penalty = **28.8**. Note also that `"PROG 211"` was stored as `PROG211`.

### 8.4 Data structures and CRUD in the terminal

Running `python manager.py` loads the sample data and tests every operation:

```
===== COURSES (12) =====
DCOMP101 - Introduction to Computing
DCOMP114 - Database Systems
DCOMP204 - Web Design
... and 9 more

===== RESULTS (253) =====
RES001: Alusine Fofanah - 78
RES002: Alusine Fofanah - 44
RES003: Ibrahim Kabba Sumah - 65
... and 245 more

########## ADD ##########
Added: Student: Mariama Jalloh (905001234)

########## UPDATE ##########
ID: 905001234
Name: Mariama Jalloh
Email: m.jalloh@example.com
Programme: BSc Information Technology
Level: 2
Updated: RES003: Ibrahim Kabba Sumah - 70

########## DELETE ##########
Students left: 40 | 905001234 still there: False

########## REPORT ##########
Alusine Fofanah's PROG211 total: 82.0 / 100
```

### 8.5 Signing up and logging in

Running `python auth.py` tests accounts, checked sign-up and permissions in memory:

```
Signed up: Alusine Fofanah (alusine, Admin)
Stored hash (first 16 characters): d8f5586163704714 ...
Signed up: Jeneba Fambuleh (jeneba, Student) | linked to 905006231
Admin created: Alusine T Lavalie (lavalie, Lecturer) | linked to LEC002
Logged in with email: Jeneba Fambuleh (jeneba, Student)
Lecturer can see courses: ['PROG105', 'PROG211']
Student can see results: 5
Error: That campus ID and email don't match our records. Use the email the school has for you, or ask the Admin.
Error: An account already exists for 905006231. Log in instead, or ask the Admin to reset the password.
Error: Only the first account can sign up as Admin. Ask the Admin to create staff accounts.
Error: Incorrect username or password.
```

The stored "hash" is different every time, because each password gets a new random salt. The plain password is never saved anywhere.

### 8.6 The saved data in PostgreSQL

**Input** (pgAdmin Query Tool, database `exam_results_db`):

```sql
SELECT r.result_id,
       s.first_name || ' ' || s.last_name AS student,
       a.title AS assessment,
       r.raw_score,
       a.max_score
FROM results r
JOIN students s    ON s.person_id = r.student_id
JOIN assessments a ON a.assessment_id = r.assessment_id
WHERE r.student_id = '905005535'
ORDER BY r.result_id;
```

**Output:**

```
 result_id |     student     |         assessment          | raw_score | max_score
-----------+-----------------+-----------------------------+-----------+-----------
 RES001    | Alusine Fofanah | OOP Final Exam              |     78.00 |    100.00
 RES002    | Alusine Fofanah | OOP Group Project           |     44.00 |     50.00
 RES011    | Alusine Fofanah | Operating Systems Exam      |     80.00 |    100.00
 RES012    | Alusine Fofanah | Linux Shell Assignment      |     45.00 |     50.00
 RES013    | Alusine Fofanah | Computing Fundamentals Exam |     87.00 |    100.00
 RES014    | Alusine Fofanah | Computer Hardware Report    |     36.00 |     40.00
 RES015    | Alusine Fofanah | Spreadsheet Assignment      |     36.00 |     40.00
(7 rows)
```

### 8.7 The database rules at work (pgAdmin)

**Input:**

```sql
SELECT * FROM v_course_totals WHERE student_id = '905005535';
SELECT fn_course_total('905005535', 'PROG211');
UPDATE results SET raw_score = 500 WHERE result_id = 'RES001';
```

**Output:**

```
 student_id |  student_name   | course_code |        course_title         | weighted_total | weight_assessed | results_counted
------------+-----------------+-------------+-----------------------------+----------------+-----------------+-----------------
 905005535  | Alusine Fofanah | DCOMP101    | Introduction to Computing   |          88.50 |          100.00 |               3
 905005535  | Alusine Fofanah | DCOMP215    | Operating Systems           |          84.00 |          100.00 |               2
 905005535  | Alusine Fofanah | PROG211     | Object Oriented Programming |          82.00 |          100.00 |               2

 fn_course_total
-----------------
           82.00

ERROR:  Score 500.00 is higher than the maximum score 100.00 for EXM002.
```

The view and the function give the same PROG211 total as the app (82), and the trigger refuses an impossible score. More results are in [`database/testing_results.md`](database/testing_results.md).

---

## 9. OOP concepts applied (PROG211)

| Concept | Where it is used |
| --- | --- |
| **Classes and objects** | 8 domain classes in `models.py`; `User`, `Scope`, `LecturerScope`, `StudentScope` and `AuthService` in `auth.py`; `AppSettings` in `settings.py`; plus `ExamManager`, `Database` and the GUI classes. A `Course` holds a `Lecturer` object; a `Result` holds a `Student` and an `Assessment` object. |
| **Instance methods** | `display_info()`, `assign_lecturer()`, `calculate_weighted_score()`, `to_tuple()` and others. |
| **Class methods** | `get_total_people()`, `get_total_students()`, `get_total_courses()`, `get_total_results()` read class-level counters. |
| **Static methods** | `Person.is_valid_email()`, `Course.is_valid_code()`, `Result.is_valid_score()`, `User.hash_password()`, `User.password_rules()`. `User` reuses `Person.is_valid_email()` to check emails. |
| **Data structures** | `ExamManager` stores students, lecturers, courses and assessments in **dictionaries** `{ID: object}` and results in a **list**. |
| **Tuples** (extra credit) | `Result.to_tuple()` and `User.to_tuple()` return unchangeable records that are passed straight to psycopg2; `User.ROLES`, `User.password_rules()` and the GUI's column headers are tuples. |
| **Encapsulation** | Every attribute is private (`self.__email`), read through `@property` getters, and changed only through setters that check the value. IDs have no setter, so they are read-only. A `User`'s password hash and salt have **no getter at all**: other code can only call `check_password()`. |
| **Single inheritance** | `Student(Person)`. |
| **Hierarchical inheritance** | `Person` → `Student` and `Lecturer`; `Assessment` → `Exam` and `Coursework`; `Scope` → `LecturerScope` and `StudentScope`; `RecordPage` → the five record pages and the Accounts page. |
| **Class methods** (factory) | `User.create()` builds a new `User` from a plain password, hashing it with a new salt. |
| **`super()`** | Each child's `__init__` calls `super().__init__(...)`; `display_info()` extends `super().display_info()`. |
| **Method overriding** | `get_role()`, `display_info()`, `calculate_weighted_score()` and `get_type()` are overridden in each child class. |
| **Abstract base classes** | `Person(ABC)` and `Assessment(ABC)` use `@abstractmethod`, so they cannot be created directly. |
| **Polymorphism** | `Result.weighted_score` calls `calculate_weighted_score()` and Python runs the `Exam` or `Coursework` version automatically. Every page calls `scope.result(r)`, `scope.course(c)` and so on: the same call shows everything to Admin and Staff, only their courses to a lecturer, and only their own results to a student, depending on which `Scope` object the user has. |

### Class diagram

```mermaid
classDiagram
    class Person {
        <<abstract>>
        -person_id
        -first_name
        -last_name
        -email
        +full_name
        +get_role()*
        +display_info()*
        +is_valid_email(email)$
        +get_total_people()$
    }
    class Student {
        -programme
        -level
        +get_role()
        +display_info()
    }
    class Lecturer {
        -department
        -specialisation
        +get_role()
        +display_info()
    }
    class Course {
        -course_code
        -title
        -credit_hours
        -lecturer
        +assign_lecturer(lecturer)
        +is_valid_code(code)$
    }
    class Assessment {
        <<abstract>>
        -assessment_id
        -title
        -course
        -max_score
        -weight
        +calculate_weighted_score(raw_score)*
        +get_type()*
    }
    class Exam {
        -duration_minutes
        -venue
        +calculate_weighted_score(raw_score)
    }
    class Coursework {
        -due_date
        -late_penalty
        +calculate_weighted_score(raw_score)
    }
    class Result {
        -result_id
        -student
        -assessment
        -raw_score
        +percentage
        +weighted_score
        +to_tuple()
        +is_valid_score(score, max_score)$
    }
    Person <|-- Student
    Person <|-- Lecturer
    Assessment <|-- Exam
    Assessment <|-- Coursework
    Course o-- Lecturer : taught by
    Assessment --> Course : belongs to
    Result --> Student
    Result --> Assessment
```

---

## 10. Database design (DCOMP114)

The full database work is in `schema.sql` and the [`database/`](database) folder, which has its own [README](database/README.md).

### 10.1 Entities, keys and relationships

| Table | Primary key | Foreign keys | Matches the class |
| --- | --- | --- | --- |
| `lecturers` | `person_id` | – | `Lecturer` |
| `students` | `person_id` | – | `Student` |
| `courses` | `course_code` | `lecturer_id` → `lecturers` | `Course` |
| `assessments` | `assessment_id` | `course_code` → `courses` | `Exam` and `Coursework` (one table, with an `assessment_type` column) |
| `results` | `result_id` | `student_id` → `students`, `assessment_id` → `assessments` | `Result` |
| `users` | `username` | (`linked_id` holds a campus or staff ID) | `User` |
| `app_settings` | `setting_key` | – | `AppSettings` |
| `results_audit` | `audit_id` | – (a history log, filled by a trigger) | – |

- **A lecturer teaches many courses.** A course has at most one lecturer, and it can have none yet.
- **A course has many assessments.**
- **A student has many results, and an assessment has many results.** So `results` links students and assessments in a many-to-many relationship, with the score on each link.
- **A student or lecturer can have at most one login account.**

### 10.2 Physical model

![Physical model](database/physical_model.png)

### 10.3 Business rules and constraints

| Rule | How the database enforces it |
| --- | --- |
| IDs are unique | Primary keys |
| A record can't be deleted while others depend on it | Foreign keys with `ON DELETE RESTRICT` |
| Level is 1 to 4, credit hours 1 to 10, weight above 0 and at most 100, scores not negative | `CHECK` constraints |
| A course code is 2 to 6 letters followed by 3 digits | `CHECK (course_code ~ '^[A-Z]{2,6}[0-9]{3}$')` |
| An exam needs a duration and venue; coursework needs a due date and late penalty | `CHECK` constraint `exam_or_coursework_details` |
| One result per student per assessment | `UNIQUE (student_id, assessment_id)` |
| A score can't be above the assessment's maximum | Trigger `results_check_score` |
| A course's assessment weights can't add up to more than 100% | Trigger `assessments_check_weight` |
| Every change to a result is recorded | Trigger `results_audit_log` writes to `results_audit` |
| Usernames and emails are unique, each user has a valid role, one account per student or lecturer | `PRIMARY KEY`, `UNIQUE`, `CHECK`, and a unique index on `linked_id` |

The rules are checked **twice**: first by the Python classes, which give friendly messages, then by PostgreSQL. So the data stays correct even when someone edits it directly in pgAdmin.

### 10.4 Normalisation (up to 3NF)

- **1NF:** every column holds one value, and every table has a primary key. There are no repeating groups; for example, the results are rows in `results`, not columns like `score1` and `score2`.
- **2NF:** every primary key is a single column, so no column can depend on only part of a key.
- **3NF:** non-key columns depend only on their own table's key. A lecturer's name is stored once in `lecturers`, and `courses` only keeps `lecturer_id`. A course title is stored once in `courses`, and `assessments` only keeps `course_code`. Percentages, weighted scores and totals are **not stored**: they are calculated by the classes, the views and the functions, so they can never get out of date.

### 10.5 Advanced PostgreSQL features

| Feature | Name | What it does |
| --- | --- | --- |
| **Views** | `v_student_results` | Every result with the student, course and assessment names, percentage and weighted score |
| | `v_course_totals` | Each student's weighted total per course (the result slip's "Course totals") |
| | `v_course_summary` | Each course's lecturer, number of students and average percentage |
| | `v_lecturer_courses` | Which lecturer teaches which course |
| **Indexes** | `idx_results_assessment`, `idx_assessments_course`, `idx_courses_lecturer`, `idx_students_name`, `idx_students_email` | Speed up the searches and joins the app uses most |
| **Functions** | `fn_percentage(score, max)` | A score as a percentage |
| | `fn_weighted_score(score, max, weight, penalty)` | One score's share of the course total, with the coursework late penalty (same rule as `calculate_weighted_score()`) |
| | `fn_course_total(student, course)` | A student's weighted total for a course (same as `ExamManager.get_course_total()`) |
| | `fn_student_average(student)` | A student's average percentage |
| **Stored procedures** | `sp_record_result(...)` | Adds a result, or changes the score if one already exists |
| | `sp_delete_student(student)` | Deletes a student, their results and their account together |
| **Triggers** | `results_check_score`, `assessments_check_weight`, `results_audit_log` | See the business rules above |
| **Transactions** | `database/transactions.sql` | `BEGIN`, `COMMIT`, `ROLLBACK` and `SAVEPOINT` demos |

**Transactions in the app:** in `database.py`, every change runs inside `with self.__connection:`. That starts a transaction, **commits** if the SQL works and **rolls back** if it fails. `ExamManager` then also undoes the change in memory, so the app and the database always agree.

### 10.6 How the database supports the application

- `database.py` is the only file that contains SQL. It uses **parameterised queries** (`%s`), so typed text can never run as SQL.
- When the app starts, it runs the SQL files, loads every table into objects (`load_from_database()`) and, on an empty database, adds the sample data.
- Every **Add, Update and Delete** in the GUI is saved at once, and the database's constraints and triggers check it again.
- Logins read the `users` table. The settings and logo are read from `app_settings`.
- The **Database** page reads the view `v_course_summary`, calls the function `fn_student_average()` and lists the `results_audit` table filled by the trigger, so the advanced features can be shown working inside the app.

---

## 11. Digital Public Goods (DPG) alignment

The [Digital Public Goods Standard](https://digitalpublicgoods.net/standard/) has nine indicators. This is how the project addresses each one.

| # | DPG indicator | How this project meets it |
| --- | --- | --- |
| 1 | **Relevance to the Sustainable Development Goals** | Supports **SDG 4: Quality Education** by helping schools record, protect and share exam results accurately, and by letting students see their own results. |
| 2 | **Open licensing** | Released under the **MIT License** (see `LICENSE` and [section 13](#13-license)). Anyone can use, study, change and share it. |
| 3 | **Clear ownership** | The group members are named in this README and in the `LICENSE` file, and GitHub keeps the full history of every change. |
| 4 | **Platform independence** | Uses only free, open-source tools (Python, PyQt6, PostgreSQL, psycopg2) that run on Windows, macOS and Linux. No paid or closed software is needed. |
| 5 | **Documentation** | This README covers the stack, installation, usage, sample input and output, the OOP design and the database design. The code is commented, and the `database/` folder documents every SQL file and its test results. |
| 6 | **Mechanism for extracting data** | Every table and report can be exported to **CSV** or **PDF** from the app. The data is in an open PostgreSQL database with a documented schema, so it can also be exported with SQL, pgAdmin or `pg_dump`. |
| 7 | **Adherence to privacy and applicable laws** | Only the data needed for results is stored. Everyone must log in, and each role sees only what it needs: students see their own results, lecturers their own courses. Passwords are stored only as salted hashes, and database passwords stay in `db_config.ini`, which is never uploaded. The group members' real campus IDs and emails are used with the lecturer's permission. The other sample students, all lecturer emails and all scores are made up. |
| 8 | **Adherence to standards and best practices** | PEP 8 naming; separate GUI, logic and database layers; parameterised SQL; a normalised (3NF) database with constraints; standard password hashing (PBKDF2-SHA256, 200,000 rounds) with a constant-time comparison and a lockout; and the accessibility practices listed below. |
| 9 | **Do no harm** | Input is checked by the app **and** the database, deletes ask for confirmation, records others depend on can't be deleted by accident, changes to results are logged, and there is no tracking and no hidden data upload. |

---

## 12. Accessibility

- Every field has a **visible label** and an **accessible name** for screen readers.
- The **Tab key** moves through the fields in a logical order, and the focused button is outlined.
- Text is at least **11 pt**, and the **Larger text** setting raises everything by 2 pt.
- **Dark and light themes**, both designed for strong contrast; the selected row and active menu item use white text on blue.
- **Keyboard shortcuts** for every page (`Ctrl+1` to `Ctrl+9`), Quick find (`Ctrl+K`), page search (`Ctrl+F`), a new record (`Ctrl+N`) and printing (`Ctrl+P`).
- Every search box **says what it searches** (name or ID), and an empty result shows a plain message instead of a blank table.
- The dashboard chart has a **text description** of its values for screen readers.
- Users can choose the **theme, accent colour and text size** that are easiest for them to read on the Settings page.
- Result slips can be **printed or saved as PDF**, for students who need paper copies or want to keep them offline.
- Buttons have **tooltips** explaining what they do.
- Errors appear in **plain-language messages** that say how to fix the problem; on the log in screen they appear right under the form.
- The log in screen works fully from the keyboard (**Enter** submits), has a **show password** eye button and a light/dark switch, and the sign-up form shows the password rules as a live checklist.
- Locked fields are **greyed out**, so it is clear what can and cannot be changed.

---

## 13. License

This project is released under the **MIT License**. The full text is in the [`LICENSE`](LICENSE) file.

**What the MIT License allows.** Anyone may use, copy, change, merge, publish and share the software, for free and for any purpose. The only condition is that they keep our copyright notice and the license text. The software comes "as is", without any warranty, so the authors are not responsible for problems caused by using it.

**Why we chose it:**

- **It meets the DPG standard.** Indicator 2 requires an approved open license, and MIT is one of the licenses approved by the Open Source Initiative.
- **It is short and easy to understand.** The whole license is one paragraph of permission and one disclaimer, so every member can explain it.
- **It lets other schools reuse the system.** A school in Sierra Leone or elsewhere could adapt it for its own exam office without asking us or paying anything, which supports SDG 4.
- **It works with the tools we use.** Python and PostgreSQL have permissive licenses like MIT. psycopg2 uses the LGPL and PyQt6 the GPL v3, which both allow free use in open-source projects. MIT is compatible with the GPL: our own code stays MIT, and anyone who shares the app bundled with PyQt6 follows the GPL's conditions for that bundle.
- **It protects the group.** The "as is" clause means we are not legally responsible if someone uses our student project in a way that goes wrong.

The copyright belongs to the six named group members (2026).

---

## 14. Screenshots

**Login Screen**

<img width="960" height="504" alt="image" src="https://github.com/user-attachments/assets/31562b22-becc-4e3c-b59d-2aaadadd571b" />


**Dashboard**


<img width="960" height="505" alt="image" src="https://github.com/user-attachments/assets/6835d3c2-2ba3-46b0-a7da-ac3a644ae328" />



**Student**


<img width="960" height="503" alt="image" src="https://github.com/user-attachments/assets/37a40aad-8515-46fa-bf09-441c23735685" />


**Lecturers**


<img width="959" height="502" alt="image" src="https://github.com/user-attachments/assets/17d1adf2-c633-4118-9075-9a0b56367700" />


**Courses**


<img width="959" height="505" alt="image" src="https://github.com/user-attachments/assets/f1b8e6d5-1be4-451c-9b1e-a5b5302eb96f" />


**Assessments**


<img width="960" height="505" alt="image" src="https://github.com/user-attachments/assets/b26b71fe-92ce-49af-b4c6-f490b58c2f78" />


**Results**


<img width="960" height="505" alt="image" src="https://github.com/user-attachments/assets/c32e7b50-60ee-4675-99bf-99942b2ffc58" />


**Student Report**


<img width="959" height="505" alt="image" src="https://github.com/user-attachments/assets/5bce8d23-c11c-48d6-a563-271fbdb0850f" />


**Database**


<img width="960" height="505" alt="image" src="https://github.com/user-attachments/assets/4846fb18-26c8-4fed-9dfd-f35a34fd0f93" />


**Settings**


<img width="960" height="505" alt="image" src="https://github.com/user-attachments/assets/5f78360f-940d-41f5-8b35-6d584a1ceb48" />


**About**


<img width="406" height="260" alt="image" src="https://github.com/user-attachments/assets/d66c8f24-de9b-4e07-a357-4f5d3e79358d" />


**PgAdmin Showing All The Tables**


<img width="959" height="505" alt="image" src="https://github.com/user-attachments/assets/008ff0b9-64b0-4d1a-95a3-43b0b4d5b6c1" />


**Showing Result of Students In PostgreSQL**


<img width="710" height="473" alt="image" src="https://github.com/user-attachments/assets/9dc7ec91-4c26-46b1-8ccb-1c23c1de2f15" />


## 15. Troubleshooting

| Problem | Solution |
| --- | --- |
| `python` or `pip` is not recognized (Windows) | Use `py` instead, e.g. `py main.py` and `py -m pip install -r requirements.txt`. |
| *"The settings file 'db_config.ini' was not found"* | Copy `db_config.example.ini`, rename the copy to `db_config.ini`, and add your password. |
| *"password authentication failed"* | The password in `db_config.ini` does not match your PostgreSQL password. |
| *"Could not connect to PostgreSQL"* / *"Connection refused"* | PostgreSQL is not running. On Windows, run `Get-Service *postgres*` in PowerShell; if it says *Stopped*, start it with `Start-Service <service name>` as administrator. |
| The app opens but says changes will **not** be saved | It could not connect to the database. Run `python database.py` to see the exact problem. |
| *"'database/functions.sql' was not found"* | The `database` folder is missing. Download or pull the whole project, not just the `.py` files. |
| *"The pgAdmin 4 server could not be contacted"* | This is a pgAdmin problem only; the app still works. Close pgAdmin, rename the `%APPDATA%\pgAdmin` folder, and open pgAdmin again. |
| `ModuleNotFoundError: No module named 'PyQt6'` | Run `pip install -r requirements.txt` with the same Python you use to run the app. |
| *"Too many failed attempts"* | Wait 30 seconds, then try again with the correct password. |
| Forgot a password | Ask the Admin: on the **Accounts** page they click the account, type a new password and click **Update**. |
| pgAdmin says *"connection timeout expired"*, or `Get-Service` shows *Stopped* and it won't start | The laptop probably switched off suddenly and left a lock file. In `C:\Program Files\PostgreSQL\18\data`, delete **postmaster.pid** (only that file), then start the service in **Services** (run as administrator) and set its Startup type to **Automatic**. |
| *"duplicate key value violates unique constraint pg_proc_proname_args_nsp_index"* | Two copies of an older version of the app started at the same moment. Close every copy and start it once. The current version waits its turn, so this no longer happens. |
| Someone else wants to use the project with **their own** database | They change only the `password =` line in **their own** `db_config.ini` (made from `db_config.example.ini`) to the password they chose when installing PostgreSQL. |
| *"That campus ID and email don't match our records"* | Use exactly the email stored for you on the Students (or Lecturers) page, or ask the Admin to create the account. |
| A student sees *"Record not found"* on My Results | Their student record was deleted or its ID changed. The Admin can re-add the record with the same campus ID. |

### Resetting the sample data

Sample data is only loaded into an **empty** database. To start fresh (this deletes all records **and** all accounts, but keeps the school settings and logo), run this in the project folder:

```bash
python -c "from database import Database; d = Database(); d.connect(); d.execute('TRUNCATE results_audit, results, assessments, courses, students, lecturers, users'); print('Database cleared')"
```

Then run `python main.py`. The sample data loads again, and you create a new Admin account.

---

**Acknowledgements:** Mr. Alusine T Lavalie (PROG211 Object-Oriented Programming 1), Mr. Ahmed Jelil Conteh (DCOMP114 Database Systems), and the Faculty of Information & Communication Technology, Limkokwing University of Creative Technology, Sierra Leone.
