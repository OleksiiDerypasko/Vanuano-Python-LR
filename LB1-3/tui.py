import sqlite3
from db_init import get_connection, init_db

def input_int(prompt, min_value=None, max_value=None):
    while True:
        try:
            value_str = input(prompt).strip()
            value = int(value_str)
            if min_value is not None and value < min_value:
                print(f"Значення має бути ≥ {min_value}.")
                continue
            if max_value is not None and value > max_value:
                print(f"Значення має бути ≤ {max_value}.")
                continue
            return value
        except ValueError:
            print("Помилка вводу. Введіть ціле число.")

def input_float(prompt, min_value=None, max_value=None):
    while True:
        try:
            value_str = input(prompt).strip().replace(",", ".")
            value = float(value_str)
            if min_value is not None and value < min_value:
                print(f"Значення має бути ≥ {min_value}.")
                continue
            if max_value is not None and value > max_value:
                print(f"Значення має бути ≤ {max_value}.")
                continue
            return value
        except ValueError:
            print("Помилка вводу. Введіть число.")

def input_text(prompt):
    while True:
        value = input(prompt).strip()
        if value == "":
            print("Поле не може бути порожнім.")
        else:
            return value

def list_subdivisions(conn):
    cur = conn.cursor()
    cur.execute(
        "SELECT id, subdivision_name, subdivision_type, harmful_bonus_pct "
        "FROM subdivision ORDER BY id;"
    )
    rows = cur.fetchall()
    if not rows:
        print("Підрозділів немає.")
        return
    print("\n--- Список підрозділів ---")
    for row in rows:
        print(
            f"[{row[0]}] {row[1]} | тип: {row[2]} | надбавка за шкідливість: {row[3]} %"
        )
    print()

def add_subdivision(conn):
    print("\n--- Додавання підрозділу ---")
    name = input_text("Назва підрозділу: ")
    stype = input_text("Тип підрозділу (цех/відділ/бригада/...): ")
    bonus = input_float("Надбавка за шкідливі умови (% 0..100): ", 0.0, 100.0)

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO subdivision (subdivision_name, subdivision_type, harmful_bonus_pct)
        VALUES (?, ?, ?);
        """,
        (name, stype, bonus),
    )
    conn.commit()
    print("Підрозділ додано.\n")

def edit_subdivision(conn):
    list_subdivisions(conn)
    sid = input_int("ID підрозділу для редагування: ", 1)
    cur = conn.cursor()
    cur.execute(
        "SELECT subdivision_name, subdivision_type, harmful_bonus_pct "
        "FROM subdivision WHERE id = ?;",
        (sid,),
    )
    row = cur.fetchone()
    if row is None:
        print("Підрозділ не знайдено.\n")
        return

    print("Натисніть Enter, щоб залишити значення без змін.")
    new_name = input(f"Нова назва [{row[0]}]: ").strip()
    new_type = input(f"Новий тип [{row[1]}]: ").strip()
    new_bonus_str = input(f"Нова надбавка (%) [{row[2]}]: ").strip()

    name = new_name if new_name else row[0]
    stype = new_type if new_type else row[1]
    bonus = row[2]
    if new_bonus_str:
        try:
            bonus = float(new_bonus_str.replace(",", "."))
        except ValueError:
            print("Некоректне число. Залишено старе значення надбавки.")

    cur.execute(
        """
        UPDATE subdivision
        SET subdivision_name = ?, subdivision_type = ?, harmful_bonus_pct = ?
        WHERE id = ?;
        """,
        (name, stype, bonus, sid),
    )
    conn.commit()
    print("Підрозділ оновлено.\n")

def delete_subdivision(conn):
    list_subdivisions(conn)
    sid = input_int("ID підрозділу для видалення: ", 1)
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM subdivision WHERE id = ?;", (sid,))
        conn.commit()
        if cur.rowcount == 0:
            print("Підрозділ не знайдено.")
        else:
            print("Підрозділ видалено.")
    except sqlite3.IntegrityError:
        print("Не можна видалити підрозділ, поки є пов’язані штатні одиниці.")
    print()

def list_staff_units(conn):
    cur = conn.cursor()
    cur.execute(
        "SELECT id, position_name, base_salary "
        "FROM staff_unit ORDER BY id;"
    )
    rows = cur.fetchall()
    if not rows:
        print("Штатних одиниць (посад) немає.")
        return
    print("\n--- Список посад ---")
    for row in rows:
        print(f"[{row[0]}] {row[1]} | оклад: {row[2]}")
    print()

def add_staff_unit(conn):
    print("\n--- Додавання посади ---")
    name = input_text("Назва посади: ")
    salary = input_float("Посадовий оклад: ", 0.01)

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO staff_unit (position_name, base_salary)
        VALUES (?, ?);
        """,
        (name, salary),
    )
    conn.commit()
    print("Посаду додано.\n")

def edit_staff_unit(conn):
    list_staff_units(conn)
    sid = input_int("ID посади для редагування: ", 1)
    cur = conn.cursor()
    cur.execute(
        "SELECT position_name, base_salary FROM staff_unit WHERE id = ?;",
        (sid,),
    )
    row = cur.fetchone()
    if row is None:
        print("Посаду не знайдено.\n")
        return

    print("Натисніть Enter, щоб залишити значення без змін.")
    new_name = input(f"Нова назва [{row[0]}]: ").strip()
    new_salary_str = input(f"Новий оклад [{row[1]}]: ").strip()

    name = new_name if new_name else row[0]
    salary = row[1]
    if new_salary_str:
        try:
            salary = float(new_salary_str.replace(",", "."))
        except ValueError:
            print("Некоректне число. Залишено старий оклад.")

    cur.execute(
        """
        UPDATE staff_unit
        SET position_name = ?, base_salary = ?
        WHERE id = ?;
        """,
        (name, salary, sid),
    )
    conn.commit()
    print("Посаду оновлено.\n")

def delete_staff_unit(conn):
    list_staff_units(conn)
    sid = input_int("ID посади для видалення: ", 1)
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM staff_unit WHERE id = ?;", (sid,))
        conn.commit()
        if cur.rowcount == 0:
            print("Посаду не знайдено.")
        else:
            print("Посаду видалено.")
    except sqlite3.IntegrityError:
        print("Не можна видалити посаду, поки є пов’язані записи розподілу.")
    print()

def list_assignments(conn):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id,
               s.subdivision_name,
               u.position_name,
               a.overtime_bonus_pct,
               a.vacation_days,
               a.unit_count
        FROM staff_assignment a
        JOIN subdivision s ON a.subdivision_id = s.id
        JOIN staff_unit  u ON a.staff_unit_id = u.id
        ORDER BY a.id;
        """
    )
    rows = cur.fetchall()
    if not rows:
        print("Розподілу штатних одиниць немає.")
        return
    print("\n--- Список розподілу штатних одиниць ---")
    for row in rows:
        print(
            f"[{row[0]}] Підрозділ: {row[1]} | Посада: {row[2]} "
            f"| надбавка2: {row[3]} % | відпустка: {row[4]} днів | кількість: {row[5]}"
        )
    print()

def add_assignment(conn):
    print("\n--- Додавання розподілу ---")
    print("Спочатку оберіть підрозділ:")
    list_subdivisions(conn)
    subdivision_id = input_int("ID підрозділу: ", 1)

    print("Тепер оберіть посаду:")
    list_staff_units(conn)
    staff_unit_id = input_int("ID посади: ", 1)

    bonus2 = input_float("Надбавка за ненормований день (% 0..100): ", 0.0, 100.0)
    vac = input_int("Відпустка (днів на рік 0..365): ", 0, 365)
    qty = input_int("Кількість штатних одиниць (≥1): ", 1)

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO staff_assignment
            (subdivision_id, staff_unit_id, overtime_bonus_pct, vacation_days, unit_count)
        VALUES (?, ?, ?, ?, ?);
        """,
        (subdivision_id, staff_unit_id, bonus2, vac, qty),
    )
    conn.commit()
    print("Розподіл додано.\n")

def edit_assignment(conn):
    list_assignments(conn)
    aid = input_int("ID запису розподілу для редагування: ", 1)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT subdivision_id, staff_unit_id, overtime_bonus_pct, vacation_days, unit_count
        FROM staff_assignment WHERE id = ?;
        """,
        (aid,),
    )
    row = cur.fetchone()
    if row is None:
        print("Запис розподілу не знайдено.\n")
        return

    print("Натисніть Enter, щоб залишити значення без змін.")

    print("Поточний підрозділ ID:", row[0])
    new_sub_id = input(f"Новий ID підрозділу [{row[0]}]: ").strip()
    print("Поточна посада ID:", row[1])
    new_unit_id = input(f"Новий ID посади [{row[1]}]: ").strip()

    new_bonus2 = input(f"Нова надбавка2 (%) [{row[2]}]: ").strip()
    new_vac = input(f"Нова відпустка (днів) [{row[3]}]: ").strip()
    new_qty = input(f"Нова кількість [{row[4]}]: ").strip()

    subdivision_id = int(new_sub_id) if new_sub_id else row[0]
    staff_unit_id = int(new_unit_id) if new_unit_id else row[1]

    bonus2 = row[2]
    if new_bonus2:
        try:
            bonus2 = float(new_bonus2.replace(",", "."))
        except ValueError:
            print("Некоректне число надбавки. Залишено старе значення.")

    vac = row[3]
    if new_vac:
        try:
            vac = int(new_vac)
        except ValueError:
            print("Некоректна відпустка. Залишено старе значення.")

    qty = row[4]
    if new_qty:
        try:
            qty = int(new_qty)
        except ValueError:
            print("Некоректна кількість. Залишено старе значення.")

    cur.execute(
        """
        UPDATE staff_assignment
        SET subdivision_id = ?, staff_unit_id = ?, overtime_bonus_pct = ?,
            vacation_days = ?, unit_count = ?
        WHERE id = ?;
        """,
        (subdivision_id, staff_unit_id, bonus2, vac, qty, aid),
    )
    conn.commit()
    print("Запис розподілу оновлено.\n")

def delete_assignment(conn):
    list_assignments(conn)
    aid = input_int("ID запису розподілу для видалення: ", 1)
    cur = conn.cursor()
    cur.execute("DELETE FROM staff_assignment WHERE id = ?;", (aid,))
    conn.commit()
    if cur.rowcount == 0:
        print("Запис розподілу не знайдено.")
    else:
        print("Запис розподілу видалено.")
    print()

def salary_report(conn):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id,
               s.subdivision_name,
               s.harmful_bonus_pct,
               u.position_name,
               u.base_salary,
               a.overtime_bonus_pct,
               a.vacation_days,
               a.unit_count
        FROM staff_assignment a
        JOIN subdivision s ON a.subdivision_id = s.id
        JOIN staff_unit  u ON a.staff_unit_id = u.id
        ORDER BY s.subdivision_name, u.position_name;
        """
    )
    rows = cur.fetchall()
    if not rows:
        print("Немає даних для розрахунку зарплати.\n")
        return

    print("\n--- Звіт по зарплатах ---")
    for r in rows:
        aid, sub_name, bonus1, pos_name, salary, bonus2, vac, qty = r

        gross_per_unit = salary * (1 + bonus1 / 100.0 + bonus2 / 100.0)
        tax_per_unit = gross_per_unit * 0.13
        net_per_unit = gross_per_unit - tax_per_unit

        gross_total = gross_per_unit * qty
        tax_total = tax_per_unit * qty
        net_total = net_per_unit * qty

        print(f"\nID розподілу: {aid}")
        print(f"Підрозділ: {sub_name}")
        print(f"Посада: {pos_name}")
        print(f"Оклад: {salary:.2f}")
        print(f"Надбавка за шкідливість: {bonus1:.2f} %")
        print(f"Надбавка за ненормований день: {bonus2:.2f} %")
        print(f"К-сть штатних одиниць: {qty}")
        print(f"Відпустка: {vac} днів")

        print(f"  -> Зарплата (1 одиниця, брутто): {gross_per_unit:.2f}")
        print(f"  -> Податок 13% (1 одиниця):      {tax_per_unit:.2f}")
        print(f"  -> Чиста зарплата (1 одиниця):  {net_per_unit:.2f}")

        print(f"  **Разом по {qty} од.:**")
        print(f"     Брутто:  {gross_total:.2f}")
        print(f"     Податок: {tax_total:.2f}")
        print(f"     Нетто:   {net_total:.2f}")

    print()

def subdivision_menu(conn):
    while True:
        print(
            "\n=== Підрозділи ===\n"
            "1. Показати всі\n"
            "2. Додати\n"
            "3. Редагувати\n"
            "4. Видалити\n"
            "0. Назад\n"
        )
        choice = input("Вибір: ").strip()
        if choice == "1":
            list_subdivisions(conn)
        elif choice == "2":
            add_subdivision(conn)
        elif choice == "3":
            edit_subdivision(conn)
        elif choice == "4":
            delete_subdivision(conn)
        elif choice == "0":
            break
        else:
            print("Невідомий пункт меню.")

def staff_unit_menu(conn):
    while True:
        print(
            "\n=== Посади (штатні одиниці) ===\n"
            "1. Показати всі\n"
            "2. Додати\n"
            "3. Редагувати\n"
            "4. Видалити\n"
            "0. Назад\n"
        )
        choice = input("Вибір: ").strip()
        if choice == "1":
            list_staff_units(conn)
        elif choice == "2":
            add_staff_unit(conn)
        elif choice == "3":
            edit_staff_unit(conn)
        elif choice == "4":
            delete_staff_unit(conn)
        elif choice == "0":
            break
        else:
            print("Невідомий пункт меню.")

def assignment_menu(conn):
    while True:
        print(
            "\n=== Розподіл штатних одиниць ===\n"
            "1. Показати всі\n"
            "2. Додати\n"
            "3. Редагувати\n"
            "4. Видалити\n"
            "0. Назад\n"
        )
        choice = input("Вибір: ").strip()
        if choice == "1":
            list_assignments(conn)
        elif choice == "2":
            add_assignment(conn)
        elif choice == "3":
            edit_assignment(conn)
        elif choice == "4":
            delete_assignment(conn)
        elif choice == "0":
            break
        else:
            print("Невідомий пункт меню.")

def main():
    init_db()
    conn = get_connection()
    try:
        while True:
            print(
                "\n====== Штатний розклад ======\n"
                "1. Підрозділи\n"
                "2. Посади (штатні одиниці)\n"
                "3. Розподіл штатних одиниць\n"
                "4. Звіт по зарплатах (з формулами)\n"
                "0. Вихід\n"
            )
            choice = input("Вибір: ").strip()
            if choice == "1":
                subdivision_menu(conn)
            elif choice == "2":
                staff_unit_menu(conn)
            elif choice == "3":
                assignment_menu(conn)
            elif choice == "4":
                salary_report(conn)
            elif choice == "0":
                print("Вихід.")
                break
            else:
                print("Невідомий пункт меню.")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
