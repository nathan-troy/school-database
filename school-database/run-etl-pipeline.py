import logging
import sys
import pandas as pd
import duckdb

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

DB_PATH = "school_data.db"

# Add standard undergraduate naming conventions
def assign_year_tier(year):
    if year == 1: return "Freshman"
    if year == 2: return "Sophomore"
    if year == 3: return "Junior"
    if year == 4: return "Senior"
    return "Unknown"

def execute_etl():
    conn = None
    try:
        # Extract
        df_departments = pd.read_json("raw-data/departments.json")
        df_subjects = pd.read_json("raw-data/subjects.json")
        df_staff = pd.read_csv("raw-data/staff.csv")
        df_students = pd.read_json("raw-data/students.json")
        df_classes = pd.read_csv("raw-data/classes.csv")
        df_grades = pd.read_json("raw-data/grades.json")

        # Transform
        # Standardisation
        df_departments["department_name"] = df_departments["department_name"].str.strip().str.title()
        df_students["student_name"] = df_students["student_name"].str.strip()
        df_classes["class_name"] = df_classes["class_name"].str.strip()
        df_classes["subject_code"] = df_classes["class_name"].str.split("-").str[0].str.upper()

        # Audit tracking timestamps
        current_time = pd.Timestamp.now()
        for df in [df_departments, df_subjects, df_staff, df_students, df_classes, df_grades]:
            df["extracted_at"] = current_time

        # Filtering based on year/age demographics
        initial_students = len(df_students)
        df_students = df_students.drop_duplicates(subset=["student_id"])
        df_students = df_students[df_students["student_age"] >= 18]
        
        if "is_eligible" in df_students.columns:
            df_students = df_students[df_students["is_eligible"] == True]

        dropped_students = initial_students - len(df_students)
        if dropped_students > 0:
            logger.warning(f"Filtered out {dropped_students} invalid student entities.")

        # Filtering based on business logic & structural remapping
        # Altered vague column names for easier data analysis
        df_grades = df_grades.rename(columns={"grade_number": "academic_year", "grade_id": "enrollment_id"})
        df_grades = df_grades[(df_grades["academic_year"] >= 1) & (df_grades["academic_year"] <= 4)]
        df_grades["year_tier"] = df_grades["academic_year"].apply(assign_year_tier)

        # Filtering based on academic level prerequisite validation rules, prevents first-years (freshmen) from rapidly jumping into advanced courses
        df_class_levels = df_classes[["class_id", "level"]]
        df_validation = df_grades.merge(df_class_levels, on="class_id", how="left")
        invalid_enrollments = df_validation[(df_validation["academic_year"] == 1) & (df_validation["level"] >= 200)]

        initial_grades = len(df_grades)
        df_grades = df_grades[~df_grades["enrollment_id"].isin(invalid_enrollments["enrollment_id"])]
        dropped_freshmen_classes = initial_grades - len(df_grades)
        if dropped_freshmen_classes > 0:
            logger.warning(f"Dropped {dropped_freshmen_classes} invalid freshman advanced registrations.")

        # Maintains top-down flow/cascading referential integrity sequence
        df_subjects = df_subjects[df_subjects["department_id"].isin(df_departments["department_id"])]
        df_staff = df_staff[
            df_staff["department_id"].isin(df_departments["department_id"]) &
            df_staff["subject_id"].isin(df_subjects["subject_id"])
        ]
        df_classes = df_classes[df_classes["staff_id"].isin(df_staff["staff_id"])]
        df_grades = df_grades[
            df_grades["student_id"].isin(df_students["student_id"]) &
            df_grades["class_id"].isin(df_classes["class_id"])
        ]

        # Load
        conn = duckdb.connect(DB_PATH)
        conn.execute("BEGIN TRANSACTION;")

        for table in ["grades", "classes", "students", "staff", "subjects", "departments"]:
            conn.execute(f"TRUNCATE TABLE {table};")

        conn.execute("INSERT INTO departments SELECT department_id, department_name, extracted_at FROM df_departments;")
        conn.execute("INSERT INTO subjects SELECT subject_id, department_id, subject_name, staff_count, extracted_at FROM df_subjects;")
        conn.execute("INSERT INTO staff SELECT staff_id, subject_id, department_id, extracted_at FROM df_staff;")
        conn.execute("INSERT INTO students SELECT student_id, student_name, student_age, extracted_at FROM df_students;")
        conn.execute("INSERT INTO classes SELECT class_id, staff_id, class_name, level, points, subject_code, extracted_at FROM df_classes;")

        conn.execute("INSERT INTO grades SELECT enrollment_id, student_id, class_id, academic_year, year_tier, extracted_at FROM df_grades;")

        conn.execute("COMMIT;")

    except FileNotFoundError as e:
        logger.error(f"Critial failure - source file missing: {e}")
        if conn is not None:
            conn.execute("ROLLBACK;")
        raise
    
    except Exception as e:
        logger.error(f"Unexpected Exception error encountered during run: {e}")
        if conn is not None:
            conn.execute("ROLLBACK;")
        raise
    
    finally:
        if conn is not None:
            conn.close()
            logger.info("Pipeline connection closed")
    
if __name__ == "__main__":
    execute_etl()