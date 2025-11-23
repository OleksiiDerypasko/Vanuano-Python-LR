import sys
import sqlite3

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QShortcut,
    QFileDialog,
    QHeaderView,
)

from db_init import init_db, get_connection
from ui_mainwindow import Ui_MainWindow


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
            )
        )
    return result

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        init_db()
        self.conn = get_connection()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)



        self.create_shortcuts()
        self.connect_signals()

        self.refresh_all()

        self.show_status("Готово")

    def show_status(self, text):
        self.statusBar().showMessage(text, 5000)

    def create_shortcuts(self):
        shortcut_refresh = QShortcut(QKeySequence("Ctrl+R"), self)
        shortcut_refresh.activated.connect(self.refresh_all)

        shortcut_f5 = QShortcut(QKeySequence(Qt.Key_F5), self)
        shortcut_f5.activated.connect(self.refresh_all)

        shortcut_quit = QShortcut(QKeySequence("Ctrl+Q"), self)
        shortcut_quit.activated.connect(self.close)

    def connect_signals(self):
        u = self.ui

        u.actionExportWord.triggered.connect(self.export_to_word)
        u.actionExportExcel.triggered.connect(self.export_to_excel)
        u.actionExit.triggered.connect(self.close)

        u.table_sub.cellClicked.connect(self.on_sub_table_click)
        u.btn_sub_add.clicked.connect(self.add_subdivision)
        u.btn_sub_update.clicked.connect(self.update_subdivision)
        u.btn_sub_delete.clicked.connect(self.delete_subdivision)
        u.btn_sub_clear.clicked.connect(self.clear_sub_form)

        u.table_staff.cellClicked.connect(self.on_staff_click)
        u.btn_staff_add.clicked.connect(self.add_staff)
        u.btn_staff_update.clicked.connect(self.update_staff)
        u.btn_staff_delete.clicked.connect(self.delete_staff)
        u.btn_staff_clear.clicked.connect(self.clear_staff_form)

        u.table_ass.cellClicked.connect(self.on_ass_click)
        u.btn_ass_add.clicked.connect(self.add_assignment)
        u.btn_ass_update.clicked.connect(self.update_assignment)
        u.btn_ass_delete.clicked.connect(self.delete_assignment)
        u.btn_ass_clear.clicked.connect(self.clear_ass_form)

        u.btn_sal_refresh.clicked.connect(self.refresh_salary)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.show_status(f"Клік мишею: x={event.x()}, y={event.y()}")
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        idx = self.ui.tabs.currentIndex()
        if event.key() == Qt.Key_Delete:
            if idx == 0:
                self.delete_subdivision()
            elif idx == 1:
                self.delete_staff()
            elif idx == 2:
                self.delete_assignment()
        super().keyPressEvent(event)


    # Підрозділи

    def refresh_subdivisions(self):
        rows = fetch_all_subdivisions(self.conn)
        table = self.ui.table_sub
        table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                if c_idx == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                table.setItem(r_idx, c_idx, item)
        table.resizeColumnsToContents()

    def on_sub_table_click(self, row, column):
        table = self.ui.table_sub
        id_item = table.item(row, 0)
        name_item = table.item(row, 1)
        type_item = table.item(row, 2)
        bonus_item = table.item(row, 3)

        if id_item:
            self.ui.sub_id_edit.setText(id_item.text())
        if name_item:
            self.ui.sub_name_edit.setText(name_item.text())
        if type_item:
            self.ui.sub_type_combo.setCurrentText(type_item.text())
        if bonus_item:
            try:
                self.ui.sub_bonus_spin.setValue(float(bonus_item.text()))
            except ValueError:
                self.ui.sub_bonus_spin.setValue(0.0)

        self.show_status(f"Вибрано підрозділ ID {self.ui.sub_id_edit.text()}")

    def clear_sub_form(self):
        self.ui.sub_id_edit.clear()
        self.ui.sub_name_edit.clear()
        self.ui.sub_type_combo.setCurrentIndex(0)
        self.ui.sub_bonus_spin.setValue(0.0)

    def add_subdivision(self):
        name = self.ui.sub_name_edit.text().strip()
        stype = self.ui.sub_type_combo.currentText().strip()
        bonus = self.ui.sub_bonus_spin.value()

        if not name or not stype:
            QMessageBox.warning(self, "Помилка", "Назва і Тип мають бути заповнені.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO subdivision (subdivision_name, subdivision_type, harmful_bonus_pct) "
            "VALUES (?, ?, ?);",
            (name, stype, bonus),
        )
        self.conn.commit()
        self.refresh_subdivisions()
        self.show_status("Підрозділ додано.")
        self.clear_sub_form()

    def update_subdivision(self):
        if not self.ui.sub_id_edit.text():
            QMessageBox.warning(self, "Помилка", "Оберіть підрозділ для оновлення.")
            return

        sid = int(self.ui.sub_id_edit.text())
        name = self.ui.sub_name_edit.text().strip()
        stype = self.ui.sub_type_combo.currentText().strip()
        bonus = self.ui.sub_bonus_spin.value()

        if not name or not stype:
            QMessageBox.warning(self, "Помилка", "Назва і Тип мають бути заповнені.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "UPDATE subdivision "
            "SET subdivision_name=?, subdivision_type=?, harmful_bonus_pct=? "
            "WHERE id=?;",
            (name, stype, bonus, sid),
        )
        self.conn.commit()
        self.refresh_subdivisions()
        self.show_status("Підрозділ оновлено.")

    def delete_subdivision(self):
        if not self.ui.sub_id_edit.text():
            return

        sid = int(self.ui.sub_id_edit.text())
        reply = QMessageBox.question(
            self,
            "Підтвердження",
            f"Видалити підрозділ ID {sid}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        cur = self.conn.cursor()
        try:
            cur.execute("DELETE FROM subdivision WHERE id=?;", (sid,))
            self.conn.commit()
            self.show_status("Підрозділ видалено.")
        except sqlite3.IntegrityError:
            QMessageBox.critical(
                self,
                "Помилка",
                "Не можна видалити підрозділ – є пов'язані записи розподілу.",
            )
        self.refresh_subdivisions()
        self.clear_sub_form()

    # Посади (штатні)

    def refresh_staff(self):
        rows = fetch_all_staff_units(self.conn)
        table = self.ui.table_staff
        table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                if c_idx == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                if c_idx == 2:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                table.setItem(r_idx, c_idx, item)
        table.resizeColumnsToContents()

    def on_staff_click(self, row, column):
        table = self.ui.table_staff
        id_item = table.item(row, 0)
        name_item = table.item(row, 1)
        salary_item = table.item(row, 2)

        if id_item:
            self.ui.staff_id_edit.setText(id_item.text())
        if name_item:
            self.ui.staff_name_edit.setText(name_item.text())
        if salary_item:
            try:
                self.ui.staff_salary_spin.setValue(float(salary_item.text()))
            except ValueError:
                self.ui.staff_salary_spin.setValue(0.0)

    def clear_staff_form(self):
        self.ui.staff_id_edit.clear()
        self.ui.staff_name_edit.clear()
        self.ui.staff_salary_spin.setValue(0.0)

    def add_staff(self):
        name = self.ui.staff_name_edit.text().strip()
        salary = self.ui.staff_salary_spin.value()

        if not name:
            QMessageBox.warning(self, "Помилка", "Назва посади не може бути порожньою.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO staff_unit (position_name, base_salary) VALUES (?, ?);",
            (name, salary),
        )
        self.conn.commit()
        self.refresh_staff()
        self.show_status("Посаду додано.")
        self.clear_staff_form()

    def update_staff(self):
        if not self.ui.staff_id_edit.text():
            QMessageBox.warning(self, "Помилка", "Оберіть посаду для оновлення.")
            return

        sid = int(self.ui.staff_id_edit.text())
        name = self.ui.staff_name_edit.text().strip()
        salary = self.ui.staff_salary_spin.value()

        if not name:
            QMessageBox.warning(self, "Помилка", "Назва посади не може бути порожньою.")
            return

        cur = self.conn.cursor()
        cur.execute(
            "UPDATE staff_unit SET position_name=?, base_salary=? WHERE id=?;",
            (name, salary, sid),
        )
        self.conn.commit()
        self.refresh_staff()
        self.show_status("Посаду оновлено.")

    def delete_staff(self):
        if not self.ui.staff_id_edit.text():
            return

        sid = int(self.ui.staff_id_edit.text())
        reply = QMessageBox.question(
            self,
            "Підтвердження",
            f"Видалити посаду ID {sid}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        cur = self.conn.cursor()
        try:
            cur.execute("DELETE FROM staff_unit WHERE id=?;", (sid,))
            self.conn.commit()
            self.show_status("Посаду видалено.")
        except sqlite3.IntegrityError:
            QMessageBox.critical(
                self,
                "Помилка",
                "Не можна видалити посаду – є пов'язані записи розподілу.",
            )
        self.refresh_staff()
        self.clear_staff_form()

    # Розподіл штатних одиниць

    def refresh_assignment_comboboxes(self):
        subs = fetch_all_subdivisions(self.conn)
        self.sub_map = {f"{r[0]}: {r[1]}": r[0] for r in subs}
        self.ui.ass_sub_combo.clear()
        self.ui.ass_sub_combo.addItems(self.sub_map.keys())

        units = fetch_all_staff_units(self.conn)
        self.pos_map = {f"{r[0]}: {r[1]}": r[0] for r in units}
        self.ui.ass_pos_combo.clear()
        self.ui.ass_pos_combo.addItems(self.pos_map.keys())

    def refresh_assignments(self):
        rows = fetch_all_assignments(self.conn)
        table = self.ui.table_ass
        table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            visible = row[:6]  # ID, підрозділ, посада, надбавка2, відпустка, к-сть
            for c_idx, value in enumerate(visible):
                item = QTableWidgetItem(str(value))
                if c_idx == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                table.setItem(r_idx, c_idx, item)
        table.resizeColumnsToContents()

    def on_ass_click(self, row, column):
        table = self.ui.table_ass
        id_item = table.item(row, 0)
        sub_item = table.item(row, 1)
        pos_item = table.item(row, 2)
        bonus2_item = table.item(row, 3)
        vac_item = table.item(row, 4)
        qty_item = table.item(row, 5)

        if id_item:
            self.ui.ass_id_edit.setText(id_item.text())

        if sub_item:
            text = sub_item.text()
            for i in range(self.ui.ass_sub_combo.count()):
                if text in self.ui.ass_sub_combo.itemText(i):
                    self.ui.ass_sub_combo.setCurrentIndex(i)
                    break

        if pos_item:
            text = pos_item.text()
            for i in range(self.ui.ass_pos_combo.count()):
                if text in self.ui.ass_pos_combo.itemText(i):
                    self.ui.ass_pos_combo.setCurrentIndex(i)
                    break

        if bonus2_item:
            try:
                self.ui.ass_bonus2_spin.setValue(float(bonus2_item.text()))
            except ValueError:
                self.ui.ass_bonus2_spin.setValue(0.0)

        if vac_item:
            self.ui.ass_vac_spin.setValue(int(float(vac_item.text())))

        if qty_item:
            self.ui.ass_qty_spin.setValue(int(float(qty_item.text())))

    def clear_ass_form(self):
        self.ui.ass_id_edit.clear()
        if self.ui.ass_sub_combo.count() > 0:
            self.ui.ass_sub_combo.setCurrentIndex(0)
        if self.ui.ass_pos_combo.count() > 0:
            self.ui.ass_pos_combo.setCurrentIndex(0)
        self.ui.ass_bonus2_spin.setValue(0.0)
        self.ui.ass_vac_spin.setValue(0)
        self.ui.ass_qty_spin.setValue(1)

    def add_assignment(self):
        if self.ui.ass_sub_combo.count() == 0 or self.ui.ass_pos_combo.count() == 0:
            QMessageBox.warning(self, "Помилка", "Немає підрозділів або посад.")
            return

        sub_label = self.ui.ass_sub_combo.currentText()
        pos_label = self.ui.ass_pos_combo.currentText()
        sub_id = self.sub_map.get(sub_label)
        pos_id = self.pos_map.get(pos_label)
        bonus2 = self.ui.ass_bonus2_spin.value()
        vac = self.ui.ass_vac_spin.value()
        qty = self.ui.ass_qty_spin.value()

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
        self.refresh_salary()
        self.show_status("Розподіл додано.")
        self.clear_ass_form()

    def update_assignment(self):
        if not self.ui.ass_id_edit.text():
            QMessageBox.warning(self, "Помилка", "Оберіть запис для оновлення.")
            return

        aid = int(self.ui.ass_id_edit.text())
        sub_label = self.ui.ass_sub_combo.currentText()
        pos_label = self.ui.ass_pos_combo.currentText()
        sub_id = self.sub_map.get(sub_label)
        pos_id = self.pos_map.get(pos_label)
        bonus2 = self.ui.ass_bonus2_spin.value()
        vac = self.ui.ass_vac_spin.value()
        qty = self.ui.ass_qty_spin.value()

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
        self.refresh_salary()
        self.show_status("Розподіл оновлено.")

    def delete_assignment(self):
        if not self.ui.ass_id_edit.text():
            return

        aid = int(self.ui.ass_id_edit.text())
        reply = QMessageBox.question(
            self,
            "Підтвердження",
            f"Видалити запис розподілу ID {aid}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        cur = self.conn.cursor()
        cur.execute("DELETE FROM staff_assignment WHERE id=?;", (aid,))
        self.conn.commit()
        self.refresh_assignments()
        self.refresh_salary()
        self.clear_ass_form()
        self.show_status("Розподіл видалено.")

    # Зарплатний звіт

    def refresh_salary(self):
        rows = fetch_salary_report_rows(self.conn)
        table = self.ui.table_sal
        table.setRowCount(len(rows))

        total_gross = total_tax = total_net = 0.0

        for r_idx, row in enumerate(rows):
            sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all = row
            values = [sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all]

            for c_idx, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if c_idx == 2:
                    item.setTextAlignment(Qt.AlignCenter)
                if c_idx >= 3:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                table.setItem(r_idx, c_idx, item)

            total_gross += g_all
            total_tax += t_all
            total_net += n_all

        table.resizeColumnsToContents()
        self.ui.lbl_totals.setText(
            f"Разом: Брутто={total_gross:.2f} | Податок={total_tax:.2f} | Нетто={total_net:.2f}"
        )
        self.show_status("Зарплатний звіт оновлено.")

    # Експорт у Word/Excel

    def export_to_word(self):
        try:
            from docx import Document
        except ImportError:
            QMessageBox.critical(
                self,
                "Помилка",
                "Не встановлено бібліотеку python-docx.\n"
                "Встановіть її командою:\n\npip install python-docx",
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Зберегти звіт у Word",
            "staff_report.docx",
            "Документи Word (*.docx);;Усі файли (*)",
        )
        if not path:
            return

        doc = Document()
        doc.add_heading("Штатний розклад – повні дані", level=1)

        doc.add_heading("Підрозділи", level=2)
        subs = fetch_all_subdivisions(self.conn)
        if subs:
            table = doc.add_table(rows=1, cols=4)
            hdr = table.rows[0].cells
            hdr[0].text = "ID"
            hdr[1].text = "Назва"
            hdr[2].text = "Тип"
            hdr[3].text = "Надбавка, %"
            for row in subs:
                cells = table.add_row().cells
                cells[0].text = str(row[0])
                cells[1].text = str(row[1])
                cells[2].text = str(row[2])
                cells[3].text = str(row[3])
        else:
            doc.add_paragraph("Немає даних.")

        doc.add_heading("Посади (штатні одиниці)", level=2)
        units = fetch_all_staff_units(self.conn)
        if units:
            table = doc.add_table(rows=1, cols=3)
            hdr = table.rows[0].cells
            hdr[0].text = "ID"
            hdr[1].text = "Назва посади"
            hdr[2].text = "Оклад"
            for row in units:
                cells = table.add_row().cells
                cells[0].text = str(row[0])
                cells[1].text = str(row[1])
                cells[2].text = str(row[2])
        else:
            doc.add_paragraph("Немає даних.")

        doc.add_heading("Розподіл штатних одиниць", level=2)
        assigns = fetch_all_assignments(self.conn)
        if assigns:
            table = doc.add_table(rows=1, cols=6)
            hdr = table.rows[0].cells
            hdr[0].text = "ID"
            hdr[1].text = "Підрозділ"
            hdr[2].text = "Посада"
            hdr[3].text = "Надбавка2, %"
            hdr[4].text = "Відпустка, днів"
            hdr[5].text = "Кількість"
            for row in assigns:
                cells = table.add_row().cells
                cells[0].text = str(row[0])
                cells[1].text = str(row[1])
                cells[2].text = str(row[2])
                cells[3].text = str(row[3])
                cells[4].text = str(row[4])
                cells[5].text = str(row[5])
        else:
            doc.add_paragraph("Немає даних.")

        doc.add_heading("Зарплатний звіт", level=2)
        salary_rows = fetch_salary_report_rows(self.conn)
        if salary_rows:
            table = doc.add_table(rows=1, cols=9)
            hdr = table.rows[0].cells
            hdr[0].text = "Підрозділ"
            hdr[1].text = "Посада"
            hdr[2].text = "К-сть"
            hdr[3].text = "Брутто 1"
            hdr[4].text = "Податок 1"
            hdr[5].text = "Нетто 1"
            hdr[6].text = "Брутто всі"
            hdr[7].text = "Податок всі"
            hdr[8].text = "Нетто всі"

            for r in salary_rows:
                sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all = r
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
        self.show_status(f"Експорт у Word завершено: {path}")
        QMessageBox.information(self, "Експорт", "Дані успішно експортовано у Word.")

    def export_to_excel(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            QMessageBox.critical(
                self,
                "Помилка",
                "Не встановлено бібліотеку openpyxl.\n"
                "Встановіть її командою:\n\npip install openpyxl",
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Зберегти дані в Excel",
            "staff_report.xlsx",
            "Файли Excel (*.xlsx);;Усі файли (*)",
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
            sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all = r
            ws_sal.append(
                [sub_name, pos_name, qty, gp1, tax1, net1, g_all, t_all, n_all]
            )

        wb.save(path)
        self.show_status(f"Експорт в Excel завершено: {path}")
        QMessageBox.information(self, "Експорт", "Дані успішно експортовано в Excel.")

    # Сервісні дії

    def refresh_all(self):
        self.refresh_subdivisions()
        self.refresh_staff()
        self.refresh_assignment_comboboxes()
        self.refresh_assignments()
        self.refresh_salary()
        self.show_status("Всі дані оновлено.")

    def closeEvent(self, event):
        try:
            self.conn.close()
        except Exception:
            pass
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
