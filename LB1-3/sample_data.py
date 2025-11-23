from db_init import get_connection, init_db

def insert_sample_data():
    init_db()

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM staff_assignment;")
    cur.execute("DELETE FROM staff_unit;")
    cur.execute("DELETE FROM subdivision;")

    cur.executemany(
        """
        INSERT INTO subdivision (subdivision_name, subdivision_type, harmful_bonus_pct)
        VALUES (?, ?, ?);
        """,
        [
            ("Цех №1", "цех", 10.0),
            ("Відділ кадрів", "відділ", 0.0),
            ("Лабораторія", "бригада", 15.0),
        ],
    )

    cur.executemany(
        """
        INSERT INTO staff_unit (position_name, base_salary)
        VALUES (?, ?);
        """,
        [
            ("Інженер", 20000.0),
            ("Робітник", 15000.0),
            ("Менеджер", 25000.0),
        ],
    )

    cur.executemany(
        """
        INSERT INTO staff_assignment
            (subdivision_id, staff_unit_id, overtime_bonus_pct, vacation_days, unit_count)
        VALUES (?, ?, ?, ?, ?);
        """,
        [
            (1, 1, 20.0, 24, 3),
            (1, 2, 10.0, 24, 10),
            (2, 3, 0.0, 28, 2),
            (3, 1, 25.0, 30, 1),
        ],
    )

    conn.commit()
    conn.close()
    print("Тестові дані додано.")


if __name__ == "__main__":
    insert_sample_data()
