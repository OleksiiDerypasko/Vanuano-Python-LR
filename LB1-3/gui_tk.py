import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from db_init import init_db, get_connection

def fetch_all_subdivisions(conn):
    cur = conn.cursor()
    cur.execute(
        "SELECT id, subdivision_name, subdivision_type, harmful_bonus_pct "
        "FROM subdivision ORDER BY id;"
    )
    return cur.fetchall()

def fetch_all_staff_units(conn):
    cur = conn.cursor()
    cur.execute(
        "SELECT id, position_name, base_salary "
        "FROM staff_unit ORDER BY id;"
    )
    return cur.fetchall()

def fetch_all_assignments(conn):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.id,
               s.subdivision_name,
               u.position_name,
               a.overtime_bonus_pct,
               a.vacation_days,
               a.unit_count,
               a.subdivision_id,
               a.staff_unit_id
        FROM staff_assignment a
        JOIN subdivision s ON a.subdivision_id = s.id
        JOIN staff_unit  u ON a.staff_unit_id = u.id
        ORDER BY a.id;
        """
    )
    return cur.fetchall()

def fetch_salary_report_rows(conn):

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
    result = []
    for r in rows:
        _, sub_name, bonus1, pos_name, salary, bonus2, vac, qty = r
        gross_per_unit = salary * (1 + bonus1 / 100.0 + bonus2 / 100.0)
        tax_per_unit = gross_per_unit * 0.13
        net_per_unit = gross_per_unit - tax_per_unit

        gross_total = gross_per_unit * qty
        tax_total = tax_per_unit * qty
        net_total = net_per_unit * qty

        result.append(
            (
                sub_name,
                pos_name,
                qty,
                round(gross_per_unit, 2),
                round(tax_per_unit, 2),
                round(net_per_unit, 2),
                round(gross_total, 2),
                round(tax_total, 2),
                round(net_total, 2),
                vac,
                bonus1,
                bonus2,
                salary,
            )
        )
    return result

class StaffScheduleApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Штатний розклад – SQLite + Tkinter")
        self.geometry("1100x650")

        init_db()
        self.conn = get_connection()

        self.create_menu()
        self.create_widgets()
        self.update_status("Готово")

    def create_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(
            label="Експорт у Word (.doc/.docx)",
            command=self.export_to_word,
        )
        file_menu.add_command(
            label="Експорт у Excel (.xls/.xlsx)",
            command=self.export_to_excel,
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="Вихід",
            command=self.on_exit,
        )
        menubar.add_cascade(label="Файл", menu=file_menu)

        data_menu = tk.Menu(menubar, tearoff=0)
        data_menu.add_command(
            label="Оновити всі таблиці",
            command=self.refresh_all,
        )
        menubar.add_cascade(label="Дані", menu=data_menu)

        self.config(menu=menubar)

    def create_widgets(self):
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.status_var = tk.StringVar()
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor="w")
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.create_subdivision_tab()
        self.create_staff_unit_tab()
        self.create_assignment_tab()
        self.create_salary_tab()

    def update_status(self, text):
        self.status_var.set(text)

    def create_subdivision_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Підрозділи")

        upper = ttk.Frame(tab)
        upper.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "name", "type", "bonus")
        self.sub_tree = ttk.Treeview(
            upper, columns=columns, show="headings", selectmode="browse"
        )
        self.sub_tree.heading("id", text="ID")
        self.sub_tree.heading("name", text="Назва підрозділу")
        self.sub_tree.heading("type", text="Тип")
        self.sub_tree.heading("bonus", text="Надбавка, %")

        self.sub_tree.column("id", width=40, anchor="center")
        self.sub_tree.column("name", width=250)
        self.sub_tree.column("type", width=150)
        self.sub_tree.column("bonus", width=100, anchor="center")

        vsb = ttk.Scrollbar(upper, orient="vertical", command=self.sub_tree.yview)
        self.sub_tree.configure(yscrollcommand=vsb.set)

        self.sub_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.sub_tree.bind("<<TreeviewSelect>>", self.on_subdivision_select)

        lower = ttk.LabelFrame(tab, text="Параметри підрозділу")
        lower.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(lower, text="ID:").grid(row=0, column=0, sticky="e", padx=5, pady=2)
        self.sub_id_var = tk.StringVar()
        self.sub_id_entry = ttk.Entry(lower, textvariable=self.sub_id_var, state="readonly", width=10)
        self.sub_id_entry.grid(row=0, column=1, sticky="w", padx=5, pady=2)

        ttk.Label(lower, text="Назва:").grid(row=1, column=0, sticky="e", padx=5, pady=2)
        self.sub_name_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.sub_name_var, width=40).grid(
            row=1, column=1, sticky="w", padx=5, pady=2
        )

        ttk.Label(lower, text="Тип:").grid(row=2, column=0, sticky="e", padx=5, pady=2)
        self.sub_type_var = tk.StringVar()
        self.sub_type_cb = ttk.Combobox(
            lower,
            textvariable=self.sub_type_var,
            values=["цех", "відділ", "бригада", "служба", "інше"],
            width=37,
        )
        self.sub_type_cb.grid(row=2, column=1, sticky="w", padx=5, pady=2)

        ttk.Label(lower, text="Надбавка за шкідливість, %:").grid(
            row=3, column=0, sticky="e", padx=5, pady=2
        )
        self.sub_bonus_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.sub_bonus_var, width=10).grid(
            row=3, column=1, sticky="w", padx=5, pady=2
        )

        btn_frame = ttk.Frame(lower)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=5)

        ttk.Button(btn_frame, text="Додати", command=self.add_subdivision).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Оновити", command=self.update_subdivision).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Видалити", command=self.delete_subdivision).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Очистити форму", command=self.clear_subdivision_form).pack(
            side=tk.LEFT, padx=5
        )

        self.refresh_subdivisions()

    def refresh_subdivisions(self):
        for i in self.sub_tree.get_children():
            self.sub_tree.delete(i)
        for row in fetch_all_subdivisions(self.conn):
            self.sub_tree.insert("", tk.END, values=row)

    def clear_subdivision_form(self):
        self.sub_id_var.set("")
        self.sub_name_var.set("")
        self.sub_type_var.set("")
        self.sub_bonus_var.set("")

    def on_subdivision_select(self, event):
        sel = self.sub_tree.selection()
        if not sel:
            return
        values = self.sub_tree.item(sel[0], "values")
        self.sub_id_var.set(values[0])
        self.sub_name_var.set(values[1])
        self.sub_type_var.set(values[2])
        self.sub_bonus_var.set(values[3])

    def add_subdivision(self):
        name = self.sub_name_var.get().strip()
        stype = self.sub_type_var.get().strip()
        bonus_str = self.sub_bonus_var.get().strip().replace(",", ".")
        if not name or not stype or not bonus_str:
            messagebox.showwarning("Помилка", "Усі поля мають бути заповнені.")
            return
        try:
            bonus = float(bonus_str)
        except ValueError:
            messagebox.showwarning("Помилка", "Надбавка має бути числом.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO subdivision (subdivision_name, subdivision_type, harmful_bonus_pct) "
            "VALUES (?, ?, ?);",
            (name, stype, bonus),
        )
        self.conn.commit()
        self.refresh_subdivisions()
        self.update_status("Підрозділ додано.")

    def update_subdivision(self):
        if not self.sub_id_var.get():
            messagebox.showwarning("Помилка", "Спочатку оберіть підрозділ у списку.")
            return
        sid = int(self.sub_id_var.get())
        name = self.sub_name_var.get().strip()
        stype = self.sub_type_var.get().strip()
        bonus_str = self.sub_bonus_var.get().strip().replace(",", ".")
        if not name or not stype or not bonus_str:
            messagebox.showwarning("Помилка", "Усі поля мають бути заповнені.")
            return
        try:
            bonus = float(bonus_str)
        except ValueError:
            messagebox.showwarning("Помилка", "Надбавка має бути числом.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "UPDATE subdivision SET subdivision_name=?, subdivision_type=?, harmful_bonus_pct=? "
            "WHERE id=?;",
            (name, stype, bonus, sid),
        )
        self.conn.commit()
        self.refresh_subdivisions()
        self.update_status("Підрозділ оновлено.")

    def delete_subdivision(self):
        if not self.sub_id_var.get():
            messagebox.showwarning("Помилка", "Спочатку оберіть підрозділ у списку.")
            return
        sid = int(self.sub_id_var.get())
        if not messagebox.askyesno(
            "Підтвердження", f"Видалити підрозділ ID {sid}? Пов'язані записи можуть блокувати видалення."
        ):
            return
        cur = self.conn.cursor()
        try:
            cur.execute("DELETE FROM subdivision WHERE id=?;", (sid,))
            self.conn.commit()
            if cur.rowcount == 0:
                messagebox.showinfo("Інфо", "Підрозділ не знайдено.")
            else:
                self.update_status("Підрозділ видалено.")
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Помилка",
                "Неможливо видалити підрозділ, поки є пов'язані записи розподілу.",
            )
        self.refresh_subdivisions()
        self.clear_subdivision_form()

    def create_staff_unit_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Посади")

        upper = ttk.Frame(tab)
        upper.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "position", "salary")
        self.staff_tree = ttk.Treeview(
            upper, columns=columns, show="headings", selectmode="browse"
        )
        self.staff_tree.heading("id", text="ID")
        self.staff_tree.heading("position", text="Назва посади")
        self.staff_tree.heading("salary", text="Оклад")

        self.staff_tree.column("id", width=40, anchor="center")
        self.staff_tree.column("position", width=250)
        self.staff_tree.column("salary", width=100, anchor="e")

        vsb = ttk.Scrollbar(upper, orient="vertical", command=self.staff_tree.yview)
        self.staff_tree.configure(yscrollcommand=vsb.set)

        self.staff_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.staff_tree.bind("<<TreeviewSelect>>", self.on_staff_select)

        lower = ttk.LabelFrame(tab, text="Параметри посади")
        lower.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(lower, text="ID:").grid(row=0, column=0, sticky="e", padx=5, pady=2)
        self.staff_id_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.staff_id_var, state="readonly", width=10).grid(
            row=0, column=1, sticky="w", padx=5, pady=2
        )

        ttk.Label(lower, text="Назва посади:").grid(row=1, column=0, sticky="e", padx=5, pady=2)
        self.staff_name_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.staff_name_var, width=40).grid(
            row=1, column=1, sticky="w", padx=5, pady=2
        )

        ttk.Label(lower, text="Оклад:").grid(row=2, column=0, sticky="e", padx=5, pady=2)
        self.staff_salary_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.staff_salary_var, width=12).grid(
            row=2, column=1, sticky="w", padx=5, pady=2
        )

        btn_frame = ttk.Frame(lower)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=5)

        ttk.Button(btn_frame, text="Додати", command=self.add_staff).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Оновити", command=self.update_staff).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Видалити", command=self.delete_staff).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Очистити форму", command=self.clear_staff_form).pack(
            side=tk.LEFT, padx=5
        )

        self.refresh_staff_units()

    def refresh_staff_units(self):
        for i in self.staff_tree.get_children():
            self.staff_tree.delete(i)
        for row in fetch_all_staff_units(self.conn):
            self.staff_tree.insert("", tk.END, values=row)

    def clear_staff_form(self):
        self.staff_id_var.set("")
        self.staff_name_var.set("")
        self.staff_salary_var.set("")

    def on_staff_select(self, event):
        sel = self.staff_tree.selection()
        if not sel:
            return
        values = self.staff_tree.item(sel[0], "values")
        self.staff_id_var.set(values[0])
        self.staff_name_var.set(values[1])
        self.staff_salary_var.set(values[2])

    def add_staff(self):
        name = self.staff_name_var.get().strip()
        salary_str = self.staff_salary_var.get().strip().replace(",", ".")
        if not name or not salary_str:
            messagebox.showwarning("Помилка", "Усі поля мають бути заповнені.")
            return
        try:
            salary = float(salary_str)
        except ValueError:
            messagebox.showwarning("Помилка", "Оклад має бути числом.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO staff_unit (position_name, base_salary) VALUES (?, ?);",
            (name, salary),
        )
        self.conn.commit()
        self.refresh_staff_units()
        self.update_status("Посаду додано.")

    def update_staff(self):
        if not self.staff_id_var.get():
            messagebox.showwarning("Помилка", "Спочатку оберіть посаду у списку.")
            return
        sid = int(self.staff_id_var.get())
        name = self.staff_name_var.get().strip()
        salary_str = self.staff_salary_var.get().strip().replace(",", ".")
        if not name or not salary_str:
            messagebox.showwarning("Помилка", "Усі поля мають бути заповнені.")
            return
        try:
            salary = float(salary_str)
        except ValueError:
            messagebox.showwarning("Помилка", "Оклад має бути числом.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "UPDATE staff_unit SET position_name=?, base_salary=? WHERE id=?;",
            (name, salary, sid),
        )
        self.conn.commit()
        self.refresh_staff_units()
        self.update_status("Посаду оновлено.")

    def delete_staff(self):
        if not self.staff_id_var.get():
            messagebox.showwarning("Помилка", "Спочатку оберіть посаду у списку.")
            return
        sid = int(self.staff_id_var.get())
        if not messagebox.askyesno(
            "Підтвердження", f"Видалити посаду ID {sid}? Пов'язані записи можуть блокувати видалення."
        ):
            return
        cur = self.conn.cursor()
        try:
            cur.execute("DELETE FROM staff_unit WHERE id=?;", (sid,))
            self.conn.commit()
            if cur.rowcount == 0:
                messagebox.showinfo("Інфо", "Посаду не знайдено.")
            else:
                self.update_status("Посаду видалено.")
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Помилка",
                "Неможливо видалити посаду, поки є пов'язані записи розподілу.",
            )
        self.refresh_staff_units()
        self.clear_staff_form()

    def create_assignment_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Розподіл штатних одиниць")

        upper = ttk.Frame(tab)
        upper.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "sub", "pos", "bonus2", "vac", "qty")
        self.ass_tree = ttk.Treeview(
            upper, columns=columns, show="headings", selectmode="browse"
        )
        for col, txt, w in [
            ("id", "ID", 40),
            ("sub", "Підрозділ", 220),
            ("pos", "Посада", 220),
            ("bonus2", "Надбавка2, %", 110),
            ("vac", "Відпустка, днів", 110),
            ("qty", "Кількість", 80),
        ]:
            self.ass_tree.heading(col, text=txt)
            self.ass_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(upper, orient="vertical", command=self.ass_tree.yview)
        self.ass_tree.configure(yscrollcommand=vsb.set)

        self.ass_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.ass_tree.bind("<<TreeviewSelect>>", self.on_assignment_select)

        lower = ttk.LabelFrame(tab, text="Параметри розподілу")
        lower.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(lower, text="ID:").grid(row=0, column=0, sticky="e", padx=5, pady=2)
        self.ass_id_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.ass_id_var, state="readonly", width=10).grid(
            row=0, column=1, sticky="w", padx=5, pady=2
        )

        ttk.Label(lower, text="Підрозділ:").grid(row=1, column=0, sticky="e", padx=5, pady=2)
        self.ass_sub_var = tk.StringVar()
        self.ass_sub_cb = ttk.Combobox(lower, textvariable=self.ass_sub_var, width=40)
        self.ass_sub_cb.grid(row=1, column=1, sticky="w", padx=5, pady=2)

        ttk.Label(lower, text="Посада:").grid(row=2, column=0, sticky="e", padx=5, pady=2)
        self.ass_pos_var = tk.StringVar()
        self.ass_pos_cb = ttk.Combobox(lower, textvariable=self.ass_pos_var, width=40)
        self.ass_pos_cb.grid(row=2, column=1, sticky="w", padx=5, pady=2)

        ttk.Label(lower, text="Надбавка2, %:").grid(row=3, column=0, sticky="e", padx=5, pady=2)
        self.ass_bonus2_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.ass_bonus2_var, width=10).grid(
            row=3, column=1, sticky="w", padx=5, pady=2
        )

        ttk.Label(lower, text="Відпустка, днів:").grid(row=4, column=0, sticky="e", padx=5, pady=2)
        self.ass_vac_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.ass_vac_var, width=10).grid(
            row=4, column=1, sticky="w", padx=5, pady=2
        )

        ttk.Label(lower, text="Кількість одиниць:").grid(
            row=5, column=0, sticky="e", padx=5, pady=2
        )
        self.ass_qty_var = tk.StringVar()
        ttk.Entry(lower, textvariable=self.ass_qty_var, width=10).grid(
            row=5, column=1, sticky="w", padx=5, pady=2
        )

        btn_frame = ttk.Frame(lower)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=5)

        ttk.Button(btn_frame, text="Додати", command=self.add_assignment).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Оновити", command=self.update_assignment).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Видалити", command=self.delete_assignment).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="Очистити форму", command=self.clear_assignment_form).pack(
            side=tk.LEFT, padx=5
        )

        self.refresh_assignment_comboboxes()
        self.refresh_assignments()

    def refresh_assignment_comboboxes(self):
        subs = fetch_all_subdivisions(self.conn)
        self.sub_map = {f"{r[0]}: {r[1]}": r[0] for r in subs}
        self.ass_sub_cb["values"] = list(self.sub_map.keys())

        units = fetch_all_staff_units(self.conn)
        self.pos_map = {f"{r[0]}: {r[1]}": r[0] for r in units}
        self.ass_pos_cb["values"] = list(self.pos_map.keys())

    def refresh_assignments(self):
        for i in self.ass_tree.get_children():
            self.ass_tree.delete(i)
        for row in fetch_all_assignments(self.conn):
            self.ass_tree.insert(
                "", tk.END, values=row[:6], tags=(f"{row[6]}_{row[7]}",)
            )

    def clear_assignment_form(self):
        self.ass_id_var.set("")
        self.ass_sub_var.set("")
        self.ass_pos_var.set("")
        self.ass_bonus2_var.set("")
        self.ass_vac_var.set("")
        self.ass_qty_var.set("")

    def on_assignment_select(self, event):
        sel = self.ass_tree.selection()
        if not sel:
            return
        values = self.ass_tree.item(sel[0], "values")
        self.ass_id_var.set(values[0])
        self.ass_sub_var.set(values[1])
        self.ass_pos_var.set(values[2])
        self.ass_bonus2_var.set(values[3])
        self.ass_vac_var.set(values[4])
        self.ass_qty_var.set(values[5])

    def add_assignment(self):
        sub_label = self.ass_sub_var.get()
        pos_label = self.ass_pos_var.get()
        bonus2_str = self.ass_bonus2_var.get().strip().replace(",", ".")
        vac_str = self.ass_vac_var.get().strip()
        qty_str = self.ass_qty_var.get().strip()

        if not sub_label or not pos_label or not bonus2_str or not vac_str or not qty_str:
            messagebox.showwarning("Помилка", "Усі поля мають бути заповнені.")
            return

        try:
            sub_id = self.sub_map[sub_label]
            pos_id = self.pos_map[pos_label]
        except KeyError:
            messagebox.showwarning("Помилка", "Оберіть підрозділ та посаду зі списку.")
            return

        try:
            bonus2 = float(bonus2_str)
            vac = int(vac_str)
            qty = int(qty_str)
        except ValueError:
            messagebox.showwarning("Помилка", "Надбавка, відпустка та кількість мають бути числами.")
            return

        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO staff_assignment
                (subdivision_id, staff_unit_id, overtime_bonus_pct, vacation_days, unit_count)
            VALUES (?, ?, ?, ?, ?);
            """,
            (sub_id, pos_id, bonus2, vac, qty),
        )
        self.conn.commit()
        self.refresh_assignments()
        self.update_status("Розподіл додано.")

    def update_assignment(self):
        if not self.ass_id_var.get():
            messagebox.showwarning("Помилка", "Спочатку оберіть запис у списку.")
            return
        aid = int(self.ass_id_var.get())
        sub_label = self.ass_sub_var.get()
        pos_label = self.ass_pos_var.get()
        bonus2_str = self.ass_bonus2_var.get().strip().replace(",", ".")
        vac_str = self.ass_vac_var.get().strip()
        qty_str = self.ass_qty_var.get().strip()

        if not sub_label or not pos_label or not bonus2_str or not vac_str or not qty_str:
            messagebox.showwarning("Помилка", "Усі поля мають бути заповнені.")
            return
        try:
            sub_id = self.sub_map[sub_label]
            pos_id = self.pos_map[pos_label]
            bonus2 = float(bonus2_str)
            vac = int(vac_str)
            qty = int(qty_str)
        except (KeyError, ValueError):
            messagebox.showwarning("Помилка", "Перевірте правильність введених даних.")
            return

        cur = self.conn.cursor()
        cur.execute(
            """
            UPDATE staff_assignment
            SET subdivision_id=?, staff_unit_id=?, overtime_bonus_pct=?,
                vacation_days=?, unit_count=?
            WHERE id=?;
            """,
            (sub_id, pos_id, bonus2, vac, qty, aid),
        )
        self.conn.commit()
        self.refresh_assignments()
        self.update_status("Розподіл оновлено.")

    def delete_assignment(self):
        if not self.ass_id_var.get():
            messagebox.showwarning("Помилка", "Спочатку оберіть запис у списку.")
            return
        aid = int(self.ass_id_var.get())
        if not messagebox.askyesno("Підтвердження", f"Видалити запис ID {aid}?"):
            return
        cur = self.conn.cursor()
        cur.execute("DELETE FROM staff_assignment WHERE id=?;", (aid,))
        self.conn.commit()
        if cur.rowcount == 0:
            messagebox.showinfo("Інфо", "Запис не знайдено.")
        else:
            self.update_status("Запис розподілу видалено.")
        self.refresh_assignments()
        self.clear_assignment_form()

    def create_salary_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Зарплатний звіт")

        top = ttk.Frame(tab)
        top.pack(fill=tk.BOTH, expand=True)

        columns = (
            "sub",
            "pos",
            "qty",
            "gross1",
            "tax1",
            "net1",
            "gross_all",
            "tax_all",
            "net_all",
        )
        self.sal_tree = ttk.Treeview(
            top, columns=columns, show="headings", selectmode="browse"
        )
        headers = [
            ("sub", "Підрозділ", 180),
            ("pos", "Посада", 180),
            ("qty", "К-сть", 50),
            ("gross1", "Брутто 1", 90),
            ("tax1", "Податок 1", 90),
            ("net1", "Нетто 1", 90),
            ("gross_all", "Брутто всі", 100),
            ("tax_all", "Податок всі", 100),
            ("net_all", "Нетто всі", 100),
        ]
        for col, txt, w in headers:
            self.sal_tree.heading(col, text=txt)
            self.sal_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(top, orient="vertical", command=self.sal_tree.yview)
        self.sal_tree.configure(yscrollcommand=vsb.set)

        self.sal_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        bottom = ttk.Frame(tab)
        bottom.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(bottom, text="Оновити звіт", command=self.refresh_salary).pack(
            side=tk.LEFT, padx=5
        )

        self.total_label_var = tk.StringVar()
        ttk.Label(bottom, textvariable=self.total_label_var).pack(
            side=tk.RIGHT, padx=5
        )

        self.refresh_salary()

    def refresh_salary(self):
        for i in self.sal_tree.get_children():
            self.sal_tree.delete(i)

        rows = fetch_salary_report_rows(self.conn)
        total_gross = total_tax = total_net = 0.0
        for r in rows:
            sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all, _, _, _, _ = r
            self.sal_tree.insert(
                "",
                tk.END,
                values=(sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all),
            )
            total_gross += g_all
            total_tax += t_all
            total_net += n_all

        self.total_label_var.set(
            f"Разом по всіх: Брутто={total_gross:.2f} | Податок={total_tax:.2f} | Нетто={total_net:.2f}"
        )
        self.update_status("Звіт оновлено.")

    def refresh_all(self):
        self.refresh_subdivisions()
        self.refresh_staff_units()
        self.refresh_assignment_comboboxes()
        self.refresh_assignments()
        self.refresh_salary()
        self.update_status("Дані оновлено.")

    def export_to_word(self):
        try:
            from docx import Document
        except ImportError:
            messagebox.showerror(
                "Не встановлено бібліотеку",
                "Для експорту у Word встановіть пакет:\n\npip install python-docx",
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[
                ("Документ Word 2007+", "*.docx"),
                ("Старий формат Word", "*.doc"),
                ("Усі файли", "*.*"),
            ],
            title="Зберегти звіт у Word",
        )
        if not path:
            return

        doc = Document()
        doc.add_heading("Штатний розклад – повні дані", level=1)

        doc.add_heading("Підрозділи", level=2)
        subs = fetch_all_subdivisions(self.conn)
        if subs:
            table = doc.add_table(rows=1, cols=4)
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = "ID"
            hdr_cells[1].text = "Назва"
            hdr_cells[2].text = "Тип"
            hdr_cells[3].text = "Надбавка, %"
            for row in subs:
                row_cells = table.add_row().cells
                row_cells[0].text = str(row[0])
                row_cells[1].text = str(row[1])
                row_cells[2].text = str(row[2])
                row_cells[3].text = str(row[3])
        else:
            doc.add_paragraph("Немає даних.")

        doc.add_heading("Посади (штатні одиниці)", level=2)
        units = fetch_all_staff_units(self.conn)
        if units:
            table = doc.add_table(rows=1, cols=3)
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = "ID"
            hdr_cells[1].text = "Назва посади"
            hdr_cells[2].text = "Оклад"
            for row in units:
                row_cells = table.add_row().cells
                row_cells[0].text = str(row[0])
                row_cells[1].text = str(row[1])
                row_cells[2].text = str(row[2])
        else:
            doc.add_paragraph("Немає даних.")

        doc.add_heading("Розподіл штатних одиниць", level=2)
        assigns = fetch_all_assignments(self.conn)
        if assigns:
            table = doc.add_table(rows=1, cols=6)
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = "ID"
            hdr_cells[1].text = "Підрозділ"
            hdr_cells[2].text = "Посада"
            hdr_cells[3].text = "Надбавка2, %"
            hdr_cells[4].text = "Відпустка, днів"
            hdr_cells[5].text = "Кількість"
            for row in assigns:
                row_cells = table.add_row().cells
                row_cells[0].text = str(row[0])
                row_cells[1].text = str(row[1])
                row_cells[2].text = str(row[2])
                row_cells[3].text = str(row[3])
                row_cells[4].text = str(row[4])
                row_cells[5].text = str(row[5])
        else:
            doc.add_paragraph("Немає даних.")

        doc.add_heading("Зарплатний звіт", level=2)
        salary_rows = fetch_salary_report_rows(self.conn)
        if salary_rows:
            table = doc.add_table(rows=1, cols=9)
            hdr = [
                "Підрозділ",
                "Посада",
                "К-сть",
                "Брутто 1",
                "Податок 1",
                "Нетто 1",
                "Брутто всі",
                "Податок всі",
                "Нетто всі",
            ]
            for i, txt in enumerate(hdr):
                table.rows[0].cells[i].text = txt
            for r in salary_rows:
                sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all, *_ = r
                cells = table.add_row().cells
                cells[0].text = str(sub_name)
                cells[1].text = str(pos_name)
                cells[2].text = str(qty)
                cells[3].text = str(gp1)
                cells[4].text = str(tax1)
                cells[5].text = str(net1)
                cells[6].text = str(g_all)
                cells[7].text = str(t_all)
                cells[8].text = str(n_all)
        else:
            doc.add_paragraph("Немає даних.")

        doc.save(path)
        self.update_status(f"Експорт у Word завершено: {path}")
        messagebox.showinfo("Експорт", "Дані успішно експортовані у Word.")

    def export_to_excel(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            messagebox.showerror(
                "Не встановлено бібліотеку",
                "Для експорту в Excel встановіть пакет:\n\npip install openpyxl",
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[
                ("Файл Excel 2007+", "*.xlsx"),
                ("Старий формат Excel", "*.xls"),
                ("Усі файли", "*.*"),
            ],
            title="Зберегти дані в Excel",
        )
        if not path:
            return

        wb = Workbook()
        ws_sub = wb.active
        ws_sub.title = "Subdivisions"

        ws_sub.append(["ID", "Назва", "Тип", "Надбавка, %"])
        for row in fetch_all_subdivisions(self.conn):
            ws_sub.append(list(row))

        ws_pos = wb.create_sheet("StaffUnits")
        ws_pos.append(["ID", "Назва посади", "Оклад"])
        for row in fetch_all_staff_units(self.conn):
            ws_pos.append(list(row))

        ws_ass = wb.create_sheet("Assignments")
        ws_ass.append(["ID", "Підрозділ", "Посада", "Надбавка2, %", "Відпустка", "К-сть"])
        for row in fetch_all_assignments(self.conn):
            ws_ass.append(list(row[:6]))

        ws_sal = wb.create_sheet("SalaryReport")
        ws_sal.append(
            [
                "Підрозділ",
                "Посада",
                "К-сть",
                "Брутто 1",
                "Податок 1",
                "Нетто 1",
                "Брутто всі",
                "Податок всі",
                "Нетто всі",
            ]
        )
        for r in fetch_salary_report_rows(self.conn):
            sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all, *_ = r
            ws_sal.append(
                [sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all]
            )

        wb.save(path)
        self.update_status(f"Експорт в Excel завершено: {path}")
        messagebox.showinfo("Експорт", "Дані успішно експортовані в Excel.")

    def on_exit(self):
        if messagebox.askokcancel("Вихід", "Закрити програму?"):
            self.conn.close()
            self.destroy()

if __name__ == "__main__":
    app = StaffScheduleApp()
    app.mainloop()
