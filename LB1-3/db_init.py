import sqlite3

DB_NAME = "staff_schedule.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS subdivision (
            id                  INTEGER PRIMARY KEY,
            subdivision_name    TEXT NOT NULL, 
            subdivision_type    TEXT NOT NULL,   
            harmful_bonus_pct   REAL NOT NULL    
        );

        CREATE TABLE IF NOT EXISTS staff_unit (
            id              INTEGER PRIMARY KEY,
            position_name   TEXT NOT NULL,   
            base_salary     REAL NOT NULL    
        );

        CREATE TABLE IF NOT EXISTS staff_assignment (
            id                  INTEGER PRIMARY KEY,
            subdivision_id      INTEGER NOT NULL,   
            staff_unit_id       INTEGER NOT NULL,   
            overtime_bonus_pct  REAL NOT NULL,      
            vacation_days       INTEGER NOT NULL,   
            unit_count          INTEGER NOT NULL,   

            FOREIGN KEY (subdivision_id) REFERENCES subdivision(id),
            FOREIGN KEY (staff_unit_id)  REFERENCES staff_unit(id)
        );
        """
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Базу даних '{DB_NAME}' створено / оновлено.")

