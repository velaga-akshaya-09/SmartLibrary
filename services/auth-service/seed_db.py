"""Idempotent MongoDB seed script for Smart Library (users, catalogue, borrowing history)."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parent
SERVICES_DIR = SERVICE_DIR.parent
for path in (str(SERVICE_DIR), str(SERVICES_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.db import ensure_indexes, get_db  # noqa: E402
from app.security import hash_password  # noqa: E402

DEMO_USERS = [
    ("Asha Student", "student@smartlibrary.edu", "Student@123", "student"),
    ("Priya Librarian", "librarian@smartlibrary.edu", "Librarian@123", "librarian"),
    ("Admin User", "admin@smartlibrary.edu", "Admin@123", "admin"),
]

CATALOGUE_BOOKS = [
    {
        "isbn": "978-0132350884",
        "title": "Clean Code: A Handbook of Agile Software Craftsmanship",
        "author": "Robert C. Martin",
        "subject": "Software Engineering",
        "shelf_hint": "005.1 - Shelf A3 (Programming Practices)",
        "level": "intermediate",
        "abstract": "Presents principles, patterns, and practices for writing readable, maintainable, and clean software code with real Java case studies.",
        "total_copies": 6,
        "available_copies": 4,
        "tags": ["clean-code", "software-engineering", "refactoring"],
    },
    {
        "isbn": "978-0135957059",
        "title": "The Pragmatic Programmer",
        "author": "David Thomas, Andrew Hunt",
        "subject": "Software Engineering",
        "shelf_hint": "005.1 - Shelf A4 (Programming Practices)",
        "level": "intermediate",
        "abstract": "Covers practical software engineering wisdom from requirements gathering to debugging, automation, and career-long craftsmanship.",
        "total_copies": 5,
        "available_copies": 5,
        "tags": ["engineering", "career", "architecture"],
    },
    {
        "isbn": "978-0262046305",
        "title": "Introduction to Algorithms (CLRS)",
        "author": "Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein",
        "subject": "Computer Science",
        "shelf_hint": "005.1 - Shelf B1 (Algorithms)",
        "level": "advanced",
        "abstract": "Comprehensive reference covering data structures, dynamic programming, greedy algorithms, graph theory, and NP-completeness.",
        "total_copies": 8,
        "available_copies": 6,
        "tags": ["algorithms", "data-structures", "theory"],
    },
    {
        "isbn": "978-0262035613",
        "title": "Deep Learning",
        "author": "Ian Goodfellow, Yoshua Bengio, Aaron Courville",
        "subject": "Artificial Intelligence",
        "shelf_hint": "006.32 - Shelf C2 (Machine Learning)",
        "level": "advanced",
        "abstract": "Mathematical and conceptual foundations of deep neural networks, convolutional networks, sequence models, and generative modeling.",
        "total_copies": 4,
        "available_copies": 3,
        "tags": ["deep-learning", "neural-networks", "ai"],
    },
    {
        "isbn": "978-1098125974",
        "title": "Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow",
        "author": "Aurelien Geron",
        "subject": "Artificial Intelligence",
        "shelf_hint": "006.31 - Shelf C1 (Machine Learning)",
        "level": "beginner",
        "abstract": "Project-driven guide introducing supervised learning, ensemble methods, neural networks, and modern transformer workflows in Python.",
        "total_copies": 7,
        "available_copies": 5,
        "tags": ["machine-learning", "python", "hands-on"],
    },
    {
        "isbn": "978-1098134402",
        "title": "Natural Language Processing with Transformers",
        "author": "Lewis Tunstall, Leandro von Werra, Thomas Wolf",
        "subject": "Natural Language Processing",
        "shelf_hint": "006.35 - Shelf C4 (NLP)",
        "level": "intermediate",
        "abstract": "Explains encoder, decoder, and encoder-decoder transformer architectures with hands-on Hugging Face examples for classification, QA, and summarization.",
        "total_copies": 5,
        "available_copies": 4,
        "tags": ["nlp", "transformers", "huggingface"],
    },
    {
        "isbn": "978-1492078005",
        "title": "Designing Data-Intensive Applications",
        "author": "Martin Kleppmann",
        "subject": "Distributed Systems",
        "shelf_hint": "005.74 - Shelf D2 (Databases & Systems)",
        "level": "advanced",
        "abstract": "Deep exploration of database internals, replication, partitioning, transactions, batch/stream processing, and reliability at scale.",
        "total_copies": 6,
        "available_copies": 4,
        "tags": ["databases", "distributed-systems", "backend"],
    },
    {
        "isbn": "978-0136042594",
        "title": "Artificial Intelligence: A Modern Approach",
        "author": "Stuart Russell, Peter Norvig",
        "subject": "Artificial Intelligence",
        "shelf_hint": "006.3 - Shelf C0 (Core AI)",
        "level": "intermediate",
        "abstract": "Foundational textbook on intelligent agents, search, logic, probabilistic reasoning, machine learning, robotics, and AI ethics.",
        "total_copies": 6,
        "available_copies": 5,
        "tags": ["ai", "search", "reasoning"],
    },
    {
        "isbn": "978-0201633610",
        "title": "Design Patterns: Elements of Reusable Object-Oriented Software",
        "author": "Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides",
        "subject": "Software Engineering",
        "shelf_hint": "005.12 - Shelf A5 (Architecture)",
        "level": "intermediate",
        "abstract": "Catalogs 23 classic creational, structural, and behavioral object-oriented design patterns for flexible software architecture.",
        "total_copies": 4,
        "available_copies": 4,
        "tags": ["oop", "patterns", "architecture"],
    },
    {
        "isbn": "978-0596007126",
        "title": "Python for Data Analysis",
        "author": "Wes McKinney",
        "subject": "Data Science",
        "shelf_hint": "005.133 - Shelf E1 (Data Science)",
        "level": "beginner",
        "abstract": "Practical handbook on data wrangling, cleaning, aggregation, and visualization with pandas, NumPy, and Jupyter.",
        "total_copies": 6,
        "available_copies": 6,
        "tags": ["python", "pandas", "data-science"],
    },
    {
        "isbn": "978-0387848570",
        "title": "The Elements of Statistical Learning",
        "author": "Trevor Hastie, Robert Tibshirani, Jerome Friedman",
        "subject": "Statistics",
        "shelf_hint": "519.5 - Shelf F2 (Probability & Stats)",
        "level": "advanced",
        "abstract": "Rigorous mathematical treatment of linear models, splines, boosting, support vector machines, and unsupervised learning.",
        "total_copies": 3,
        "available_copies": 2,
        "tags": ["statistics", "math", "ml"],
    },
    {
        "isbn": "978-0134685991",
        "title": "Effective Java",
        "author": "Joshua Bloch",
        "subject": "Programming Languages",
        "shelf_hint": "005.133 - Shelf A6 (Java)",
        "level": "intermediate",
        "abstract": "Concise best-practice items covering generics, concurrency, immutability, streams, and idiomatic Java API design.",
        "total_copies": 4,
        "available_copies": 3,
        "tags": ["java", "programming", "best-practices"],
    },
]


def seed() -> None:
    ensure_indexes()
    db = get_db()
    now = datetime.now(timezone.utc)

    # 1. Seed demo users (idempotent)
    user_ids: dict[str, str] = {}
    for name, email, password, role in DEMO_USERS:
        existing = db.users.find_one({"email": email})
        if existing:
            user_ids[email] = str(existing["_id"])
            print(f"[SKIP] User already exists: {email} ({role})")
        else:
            res = db.users.insert_one(
                {
                    "name": name,
                    "email": email,
                    "password_hash": hash_password(password),
                    "role": role,
                    "created_at": now,
                }
            )
            user_ids[email] = str(res.inserted_id)
            print(f"[SEEDED] User: {email} ({role})")

    # 2. Seed catalogue books (idempotent upsert by ISBN)
    for book in CATALOGUE_BOOKS:
        db.catalogue.update_one(
            {"isbn": book["isbn"]},
            {"$setOnInsert": {**book, "created_at": now}},
            upsert=True,
        )
    print(f"[SEEDED] Catalogue count: {db.catalogue.count_documents({})}")

    # 3. Seed borrowing history for demo student if empty
    student_email = "student@smartlibrary.edu"
    student_id = user_ids[student_email]
    if db.borrowing_history.count_documents({"user_id": student_id}) == 0:
        sample_borrows = [
            {
                "user_id": student_id,
                "user_email": student_email,
                "isbn": "978-0132350884",
                "book_title": "Clean Code: A Handbook of Agile Software Craftsmanship",
                "author": "Robert C. Martin",
                "borrowed_at": now - timedelta(days=10),
                "due_date": now + timedelta(days=4),
                "returned_at": None,
                "status": "borrowed",
            },
            {
                "user_id": student_id,
                "user_email": student_email,
                "isbn": "978-1098125974",
                "book_title": "Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow",
                "author": "Aurelien Geron",
                "borrowed_at": now - timedelta(days=25),
                "due_date": now - timedelta(days=11),
                "returned_at": now - timedelta(days=12),
                "status": "returned",
            },
            {
                "user_id": student_id,
                "user_email": student_email,
                "isbn": "978-1098134402",
                "book_title": "Natural Language Processing with Transformers",
                "author": "Lewis Tunstall, Leandro von Werra, Thomas Wolf",
                "borrowed_at": now - timedelta(days=19),
                "due_date": now - timedelta(days=5),
                "returned_at": None,
                "status": "overdue",
            },
        ]
        db.borrowing_history.insert_many(sample_borrows)
        print(f"[SEEDED] Borrowing history records: {len(sample_borrows)}")
    else:
        print("[SKIP] Borrowing history already seeded for demo student.")

    print("Database seeding completed successfully.")


if __name__ == "__main__":
    seed()
