import csv
import random
import tkinter as tk
from tkinter import ttk, messagebox
from array import array
from pathlib import Path
import zipfile

import database
from logic import normalise_and_validate, summarise_records, calculate_outcome

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "learner.csv"
LEGACY_CSV_FILE = BASE_DIR / "learners.csv"
REPORT_FILE = BASE_DIR / "report.txt"


def load_csv(path=CSV_FILE):
    accepted, rejected = [], []
    if path == CSV_FILE and not path.exists() and LEGACY_CSV_FILE.exists():
        path = LEGACY_CSV_FILE
    try:
        with open(path, newline="", encoding="utf-8-sig") as csvfile:
            reader = csv.DictReader(csvfile)
            required = {"learner_id", "name", "programme", "quiz_mark", "learner_type"}
            has_registration_date = reader.fieldnames and (
                "registration_date" in reader.fieldnames or "registered_on" in reader.fieldnames
            )
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)) or not has_registration_date:
                raise ValueError("CSV headings must be: " + ", ".join(sorted(required)))
            for line_no, row in enumerate(reader, start=2):
                row["registration_date"] = row.get("registration_date") or row.get("registered_on", "")
                record, error = normalise_and_validate(row)
                if error:
                    rejected.append((line_no, error))
                else:
                    accepted.append(record)
    except (OSError, csv.Error, UnicodeError, ValueError) as exc:
        rejected.append((0, f"CSV could not be read: {exc}"))
    accepted.sort(key=lambda item: item["name"].casefold())
    return accepted, rejected


def make_report(accepted, rejected, all_records):
    summary = summarise_records(all_records)
    lines = [
        "LEARNER SUCCESS DESK REPORT",
        "=" * 32,
        f"Valid imported rows: {len(accepted)}",
        f"Rejected imported rows: {len(rejected)}",
        f"PASS learners in database: {summary['pass_count']}",
        f"AT RISK learners in database: {summary['at_risk_count']}",
        "Distinct programmes: " + (", ".join(sorted(summary["programmes"])) or "None"),
        f"Total fees for accepted database learners: R{summary['total_fees']:.2f}",
        f"Validated score array count: {len(array('i', summary['scores']))}",
        "",
        "REJECTED ROWS:"
    ]
    lines += [f"Line {line}: {reason}" for line, reason in rejected] or ["None"]
    REPORT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    content = REPORT_FILE.read_text(encoding="utf-8")
    with open(REPORT_FILE, "a", encoding="utf-8") as report:
        report.write(f"\nFinal summary: {len(all_records)} learner records currently stored.\n")
    with zipfile.ZipFile(BASE_DIR / "backup.zip", "w", zipfile.ZIP_DEFLATED) as backup:
        backup.write(REPORT_FILE, arcname="report.txt")
    return content


class LearnerApp:
    def __init__(self, root):
        self.root = root
        root.title("Learner Success Desk")
        root.geometry("1080x650")
        root.minsize(900, 560)

        form = ttk.LabelFrame(root, text="Learner details", padding=10)
        form.pack(fill="x", padx=12, pady=8)

        self.vars = {key: tk.StringVar() for key in
                     ("learner_id", "name", "programme", "quiz_mark",
                      "learner_type", "registration_date")}
        fields = [
            ("Learner ID", "learner_id"), ("Learner name", "name"),
            ("Programme", "programme"), ("Quiz mark (0-100)", "quiz_mark"),
            ("Learner type", "learner_type"), ("Registration date (YYYY-MM-DD)", "registration_date")
        ]
        for i, (label, key) in enumerate(fields):
            r, c = divmod(i, 3)
            ttk.Label(form, text=label).grid(row=r*2, column=c, sticky="w", padx=6, pady=(2, 0))
            if key == "learner_type":
                widget = ttk.Combobox(form, textvariable=self.vars[key],
                                      values=("Standard", "Funded"), state="readonly", width=25)
                self.vars[key].set("Standard")
            else:
                widget = ttk.Entry(form, textvariable=self.vars[key], width=29)
            widget.grid(row=r*2+1, column=c, sticky="ew", padx=6, pady=(0, 8))
        for c in range(3):
            form.columnconfigure(c, weight=1)

        actions = ttk.Frame(root)
        actions.pack(fill="x", padx=12, pady=4)
        for label, command in [
            ("Add", self.add), ("Find by ID", self.find),
            ("Update quiz mark", self.update), ("Delete", self.delete),
            ("Refresh", self.refresh), ("Summary", self.show_summary),
            ("Learning Break Game", self.open_game), ("Generate report", self.report)
        ]:
            ttk.Button(actions, text=label, command=command).pack(side="left", padx=3, pady=3)

        self.status = tk.StringVar(value="Ready. Data is stored locally in SQLite.")
        ttk.Label(root, textvariable=self.status, foreground="blue").pack(fill="x", padx=14, pady=5)

        table_frame = ttk.Frame(root)
        table_frame.pack(fill="both", expand=True, padx=12, pady=8)
        columns = ("learner_id", "name", "programme", "quiz_mark", "outcome",
                   "learner_type", "registration_date", "follow_up_date")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        headings = ("Learner ID", "Name", "Programme", "Mark", "Outcome",
                    "Type", "Registered", "Follow-up")
        widths = (95, 150, 130, 55, 85, 85, 105, 105)
        for col, heading, width in zip(columns, headings, widths):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.refresh()

    def form_record(self):
        raw = {key: var.get() for key, var in self.vars.items()}
        return normalise_and_validate(raw)

    def add(self):
        record, error = self.form_record()
        if error:
            self.status.set("Validation error: " + error)
            return
        try:
            database.insert_learner(record)
            self.status.set("Learner added successfully.")
            self.refresh()
        except Exception as exc:
            self.status.set("Could not add learner (ID may already exist): " + str(exc))

    def find(self):
        learner = database.get_learner(self.vars["learner_id"].get().strip())
        if not learner:
            self.status.set("No learner found with that ID.")
            return
        for key in self.vars:
            self.vars[key].set(str(learner[key]))
        self.status.set("Learner record found.")

    def update(self):
        learner_id = self.vars["learner_id"].get().strip()
        mark_text = self.vars["quiz_mark"].get().strip()
        try:
            mark = int(mark_text)
            calculate_outcome(mark)
            changed = database.update_mark(learner_id, mark)
            self.status.set("Quiz mark updated." if changed else "No learner found with that ID.")
            self.refresh()
        except ValueError as exc:
            self.status.set("Validation error: " + str(exc))

    def delete(self):
        learner_id = self.vars["learner_id"].get().strip()
        if not learner_id:
            self.status.set("Enter a learner ID before deleting.")
            return
        changed = database.delete_learner(learner_id)
        self.status.set("Learner deleted." if changed else "No learner found with that ID.")
        self.refresh()

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for r in database.get_all_learners():
            self.tree.insert("", "end", values=(
                r["learner_id"], r["name"], r["programme"], r["quiz_mark"],
                calculate_outcome(int(r["quiz_mark"])), r["learner_type"],
                r["registration_date"], r["follow_up_date"]))
        self.status.set(f"Showing {len(database.get_all_learners())} saved learner(s).")

    def show_summary(self):
        records = database.get_all_learners()
        s = summarise_records(records)
        messagebox.showinfo("Learner summary",
            f"PASS: {s['pass_count']}\nAT RISK: {s['at_risk_count']}\n"
            f"Programmes: {', '.join(sorted(s['programmes']))}\n"
            f"Total fees: R{s['total_fees']:.2f}\nScore array total: {sum(array('i', s['scores']))}")

    def report(self):
        accepted, rejected = load_csv()
        content = make_report(accepted, rejected, database.get_all_learners())
        self.status.set(f"Report generated: {REPORT_FILE.name}")
        messagebox.showinfo("Report generated", content[:1500])

    def open_game(self):
        GameWindow(self.root)

class GameWindow:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent)
        self.window.title("Learning Break Challenge")
        self.window.geometry("320x220")
        self.secret = random.randint(1, 5)
        self.attempts = 0
        self.finished = False
        ttk.Label(self.window, text="Guess the secret number (1 to 5)").pack(pady=12)
        self.guess = tk.StringVar()
        ttk.Entry(self.window, textvariable=self.guess).pack()
        ttk.Button(self.window, text="Guess", command=self.check).pack(pady=6)
        self.feedback = tk.StringVar(value="You have 3 valid attempts.")
        ttk.Label(self.window, textvariable=self.feedback, wraplength=280).pack(pady=5)
        ttk.Button(self.window, text="New Game", command=self.new_game).pack()

    def check(self):
        if self.finished:
            self.feedback.set("Game finished. Choose New Game.")
            return
        try:
            value = int(self.guess.get().strip())
            if not 1 <= value <= 5:
                raise ValueError
        except ValueError:
            self.feedback.set("Enter a whole number from 1 to 5. No attempt used.")
            return
        self.attempts += 1
        if value == self.secret:
            self.feedback.set(f"Correct! You won in {self.attempts} attempt(s).")
            self.finished = True
        elif self.attempts >= 3:
            self.feedback.set(f"You lose. The number was {self.secret}. Choose New Game.")
            self.finished = True
        elif value < self.secret:
            self.feedback.set(f"Too low. {3-self.attempts} attempt(s) left.")
        else:
            self.feedback.set(f"Too high. {3-self.attempts} attempt(s) left.")

    def new_game(self):
        self.secret = random.randint(1, 5)
        self.attempts = 0
        self.finished = False
        self.guess.set("")
        self.feedback.set("New game! You have 3 valid attempts.")


def main():
    database.initialise_database()
    accepted, rejected = load_csv()
    database.import_once(accepted)
    # Create initial report, preserving rejected-row explanations.
    try:
        make_report(accepted, rejected, database.get_all_learners())
    except (OSError, ValueError) as exc:
        print("Report generation failed:", exc)
    database.demonstrate_rollback()
    root = tk.Tk()
    LearnerApp(root)
    root.mainloop()


if __name__ == "__main__":
        main()


