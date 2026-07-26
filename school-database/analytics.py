import duckdb

def display_dashboard():
    conn = duckdb.connect("school_data.db")

    # Enrollment volume by undergraduate tier/year group
    print("\n[1] Student enrollment distribution by year tier:")
    print("-" * 50)
    cohort_data = conn.execute("""
        SELECT year_tier, COUNT(*) as enrollments
        FROM grades
        GROUP BY year_tier
        ORDER BY min(academic_year);
    """).fetchall()

    for row in cohort_data:
        print(f" {row[0]:<12} : {row[1]:>2} active students")

    # Top 5 academic departments
    print("\n[2] Top 5 most populated departments:")
    print("-" * 50)
    dept_data = conn.execute("""
        SELECT d.department_name, COUNT(g.enrollment_id) as total_students
        FROM grades g
        JOIN classes c ON g.class_id = c.class_id
        JOIN staff s ON c.staff_id = s.staff_id
        JOIN departments d ON s.department_id = d.department_id
        GROUP BY d.department_name
        ORDER BY total_students DESC
        LIMIT 5;
    """).fetchall()

    for i, row in enumerate(dept_data, 1):
        print(f"  {i}. {row[0]:<25} ({row[1]} active class enrollments)")

    # General system architecture
    print("\n[3] Core data warehouse vital statistics:")
    print("-" * 50)
    student_count = conn.execute("SELECT COUNT(*) FROM students;").fetchone()[0]
    avg_age = conn.execute("SELECT ROUND(AVG(student_age), 1) FROM students;").fetchone()[0]
    class_count = conn.execute("SELECT COUNT(*) FROM classes;").fetchone()[0]

    print(f" Distinct registered students profile: {student_count}")
    print(f"Average age: {avg_age} years old")
    print(f"Active operational courses running: {class_count}")
    print("="*60 + "\n")

    conn.close()

if __name__ == "__main__":
    display_dashboard()