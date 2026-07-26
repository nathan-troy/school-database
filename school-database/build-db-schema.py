import logging
import sys
import duckdb

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

DB_PATH = "school_data.db"

SCHEMAS = {
    "departments": """
        CREATE TABLE IF NOT EXISTS departments (
            department_id INTEGER PRIMARY KEY,
            department_name VARCHAR NOT NULL CHECK(length(department_name) > 0),
            extracted_at TIMESTAMP NOT NULL
        );
    """,
    "subjects": """
        CREATE TABLE IF NOT EXISTS subjects (
            subject_id INTEGER PRIMARY KEY,
            department_id INTEGER NOT NULL,
            subject_name VARCHAR NOT NULL,
            staff_count INTEGER DEFAULT 0,
            extracted_at TIMESTAMP NOT NULL
        );
    """,
    "staff": """
        CREATE TABLE IF NOT EXISTS staff (
            staff_id INTEGER PRIMARY KEY,
            subject_id INTEGER NOT NULL,
            department_id INTEGER NOT NULL,
            extracted_at TIMESTAMP NOT NULL
        );
    """,
    "students": """
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY,
            student_name VARCHAR NOT NULL,
            student_age INTEGER NOT NULL CHECK(student_age >= 18),
            extracted_at TIMESTAMP NOT NULL
        );
    """,
    "classes": """
        CREATE TABLE IF NOT EXISTS classes (
            class_id INTEGER PRIMARY KEY,
            staff_id INTEGER NOT NULL,
            class_name VARCHAR NOT NULL,
            level INTEGER NOT NULL,
            points INTEGER DEFAULT 0,
            subject_code VARCHAR NOT NULL,
            extracted_at TIMESTAMP NOT NULL
        );
    """,
    "grades": """
        CREATE TABLE IF NOT EXISTS grades (
            enrollment_id INTEGER PRIMARY KEY,
            student_id INTEGER NOT NULL,
            class_id INTEGER NOT NULL,
            academic_year INTEGER NOT NULL CHECK(academic_year BETWEEN 1 AND 4),
            year_tier VARCHAR NOT NULL,
            extracted_at TIMESTAMP NOT NULL
        );
    """
}

def init_database():
    conn = None
    try:
        conn = duckdb.connect(DB_PATH)
        conn.execute("BEGIN TRANSACTION;")

        for table_name, ddl_query in SCHEMAS.items():
            logger.info(f"Applying relational schema constraints for table: '{table_name}'")
            conn.execute(ddl_query)

        conn.execute("COMMIT;")

    except Exception as e:
        logger.error(f"Failure initialising schemas: {e}")
        if conn is not None:
            conn.execute("ROLLBACK;")
        raise
    finally:
        if conn is not None:
            conn.close()

if __name__ == "__main__":
    init_database()