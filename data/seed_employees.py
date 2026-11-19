"""
data/seed_employees.py

Creates data/employees.db with a single `employees` table of 30 synthetic
rows. Run this once before starting the app: `python data/seed_employees.py`.
All names and emails are obviously fake (Acme Corp Ltd domain). The `role`
column is either 'employee' or 'hr' — this is the value the /chat endpoint
receives and passes to the RAG pipeline. No passwords are stored here.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "employees.db")

EMPLOYEES = [
    (1,  "Alice Testuser",     "alice.testuser@acme-corp-ltd.fake",     "hr",       "Human Resources"),
    (2,  "Bob Fakesworth",     "bob.fakesworth@acme-corp-ltd.fake",     "employee", "Engineering"),
    (3,  "Carol Testperson",   "carol.testperson@acme-corp-ltd.fake",   "hr",       "Human Resources"),
    (4,  "Dave Mockington",    "dave.mockington@acme-corp-ltd.fake",    "employee", "Engineering"),
    (5,  "Eve Placeholder",    "eve.placeholder@acme-corp-ltd.fake",    "employee", "Engineering"),
    (6,  "Frank Synthname",    "frank.synthname@acme-corp-ltd.fake",    "employee", "Operations"),
    (7,  "Grace Dummyfield",   "grace.dummyfield@acme-corp-ltd.fake",   "employee", "Operations"),
    (8,  "Hank Fakelast",      "hank.fakelast@acme-corp-ltd.fake",      "employee", "Engineering"),
    (9,  "Iris Notreal",       "iris.notreal@acme-corp-ltd.fake",       "hr",       "Human Resources"),
    (10, "Jack Testonly",      "jack.testonly@acme-corp-ltd.fake",      "employee", "Finance"),
    (11, "Karen Exampleson",   "karen.exampleson@acme-corp-ltd.fake",   "employee", "Finance"),
    (12, "Leo Synthetic",      "leo.synthetic@acme-corp-ltd.fake",      "employee", "Engineering"),
    (13, "Mia Fakedata",       "mia.fakedata@acme-corp-ltd.fake",       "employee", "Marketing"),
    (14, "Ned Placeholder",    "ned.placeholder@acme-corp-ltd.fake",    "employee", "Marketing"),
    (15, "Olivia Dummyrow",    "olivia.dummyrow@acme-corp-ltd.fake",    "employee", "Operations"),
    (16, "Paul Testrecord",    "paul.testrecord@acme-corp-ltd.fake",    "employee", "Engineering"),
    (17, "Quinn Mockdata",     "quinn.mockdata@acme-corp-ltd.fake",     "employee", "Engineering"),
    (18, "Rosa Fakename",      "rosa.fakename@acme-corp-ltd.fake",      "employee", "Finance"),
    (19, "Sam Synthperson",    "sam.synthperson@acme-corp-ltd.fake",    "employee", "Operations"),
    (20, "Tina Notarealuser",  "tina.notarealuser@acme-corp-ltd.fake",  "hr",       "Human Resources"),
    (21, "Uma Exampledata",    "uma.exampledata@acme-corp-ltd.fake",    "employee", "Marketing"),
    (22, "Victor Testrow",     "victor.testrow@acme-corp-ltd.fake",     "employee", "Engineering"),
    (23, "Wendy Fakerecord",   "wendy.fakerecord@acme-corp-ltd.fake",   "employee", "Operations"),
    (24, "Xander Synthetic",   "xander.synthetic@acme-corp-ltd.fake",   "employee", "Finance"),
    (25, "Yara Dummyuser",     "yara.dummyuser@acme-corp-ltd.fake",     "employee", "Marketing"),
    (26, "Zoe Placeholder",    "zoe.placeholder@acme-corp-ltd.fake",    "employee", "Engineering"),
    (27, "Aaron Fakelast",     "aaron.fakelast@acme-corp-ltd.fake",     "employee", "Operations"),
    (28, "Beth Testonly",      "beth.testonly@acme-corp-ltd.fake",      "hr",       "Human Resources"),
    (29, "Chris Exampleson",   "chris.exampleson@acme-corp-ltd.fake",   "employee", "Engineering"),
    (30, "Diana Notreal",      "diana.notreal@acme-corp-ltd.fake",      "employee", "Finance"),
]


def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS employees")
    cur.execute("""
        CREATE TABLE employees (
            id         INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            email      TEXT NOT NULL,
            role       TEXT NOT NULL CHECK(role IN ('employee', 'hr')),
            department TEXT NOT NULL
        )
    """)
    cur.executemany(
        "INSERT INTO employees VALUES (?, ?, ?, ?, ?)",
        EMPLOYEES,
    )
    conn.commit()
    conn.close()
    print(f"Seeded {len(EMPLOYEES)} employees into {DB_PATH}")


if __name__ == "__main__":
    seed()
