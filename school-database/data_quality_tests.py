import logging
import sys
import duckdb

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

DB_PATH = "school_data.db"

def run_quality_checks():
    conn = duckdb.connect(DB_PATH)
    failures = 0

    try:
        # Ensure no table is empty
        tables = ["department", "subjects", "staff", "students", "classes", "grades"]
        for t in tables:
            count = conn.execute(f"SELECT COUNT(*) FROM {t};").fetchone()[0]
            if count == 0:
                logger.error(f"Error: Table '{t}' contains 0 records")
                failures += 1
            else:
                logger.info(f"Pass: Table '{t}' verified with {count} rows")

            # Primary key null check
            null_check = conn.execute("SELECT COUNT(*) FROM students WHERE student_id IS NULL;").fetchone()[0]
            if null_check > 0:
                logger.error(f"Error: Found {null_check} NULL records in students.student_id")
                failures += 1

            # Orphan check
            orphan_check = conn.execute("""
                SELECT COUNT(*) FROM grades g
                LEFT JOIN students s ON g.student_id = s.student_id
                WHERE s.student_id IS NULL;
            """).fetchone()[0]

            if orphan_check > 0:
                logger.error(f"Error: Found {orphan_check} orphan records in grades table")
                failures += 1
            else:
                logger.info("Pass: Referential integrity validated")

            # Summary assessment
            if failures > 0:
                logger.critical(f"Data quality suite failed with {failures} critical errors")
                sys.exit(1)
            else:
                logger.info("Data quality suite passed")


    finally:
        conn.close()

if __name__ == "__main__":
    run_quality_checks()