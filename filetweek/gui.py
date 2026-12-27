"""FileTweek graphical desktop interface (standard-library Tkinter)."""
import csv
from dataclasses import asdict
from datetime import datetime
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from .core import Options, execute, scan

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("FileTweek | Smart File Compare & Replace")
        self.geometry("1160x730")
        self.configure(bg="#0e1729")
        self.vars = {k: tk.StringVar(value=v) for k, v in {
            "source": "", "target": "", "policy": "newer", "match_by": "relative_path",
            "extension": "", "min_size": "0", "newer_by_seconds": "0"
        }.items()}
        self.flags = {k: tk.BooleanVar(value=v) for k, v in {
            "recursive": True, "compare_hash": False, "backup": True,
            "require_newer": False, "require_larger": False, "require_different": False
        }.items()}
        self.plan = []
        self.draw()

    def draw(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background="#17243a", foreground="white", fieldbackground="#17243a", rowheight=29)
        style.configure("Treeview.Heading", background="#2b456b", foreground="white")
        style.map("Treeview", background=[("selected", "#3769a2")])
        panel = tk.Frame(self, bg="#0e1729")
        panel.pack(fill="x", padx=22, pady=15)
        tk.Label(panel, text="FILETWEEK", font=("Segoe UI", 24, "bold"), fg="#f7faff", bg="#0e1729").pack(anchor="w")
        tk.Label(panel, text="File comparison · Custom rules · Preview before replacement", fg="#b2c5df", bg="#0e1729").pack(anchor="w")
        controls = tk.Frame(self, bg="#17243a", padx=15, pady=12)
        controls.pack(fill="x", padx=22)
        for key, label in (("source", "Source folder"), ("target", "Destination folder")):
            row = tk.Frame(controls, bg="#17243a")
            row.pack(fill="x", pady=4)
            tk.Label(row, text=label, width=20, anchor="w", bg="#17243a", fg="white").pack(side="left")
            tk.Entry(row, textvariable=self.vars[key], bg="#293c5b", fg="white", insertbackground="white").pack(side="left", fill="x", expand=True, padx=8, ipady=5)
            tk.Button(row, text="Browse", command=lambda v=self.vars[key]: v.set(filedialog.askdirectory() or v.get())).pack(side="left")
        row = tk.Frame(controls, bg="#17243a")
        row.pack(fill="x", pady=10)
        for label, key, values, width in (("Rule", "policy", ["newer","larger","different","missing","always","custom"], 11), ("Match by", "match_by", ["relative_path","filename"], 14)):
            tk.Label(row, text=label, fg="white", bg="#17243a").pack(side="left", padx=(4,6))
            ttk.Combobox(row, textvariable=self.vars[key], values=values, state="readonly", width=width).pack(side="left", padx=(0,18))
        for label, key, width in (("Extensions", "extension", 13), ("Min bytes", "min_size", 9), ("Newer by sec", "newer_by_seconds", 8)):
            tk.Label(row, text=label, fg="white", bg="#17243a").pack(side="left")
            tk.Entry(row, textvariable=self.vars[key], width=width).pack(side="left", padx=(6,14))
        toggles = tk.Frame(controls, bg="#17243a")
        toggles.pack(fill="x")
        for label, key in (("Recursive","recursive"), ("SHA-256","compare_hash"), ("Backup originals","backup"), ("Custom newer","require_newer"), ("Custom larger","require_larger"), ("Custom different","require_different")):
            tk.Checkbutton(toggles, text=label, variable=self.flags[key], bg="#17243a", fg="white", activeforeground="white", activebackground="#17243a", selectcolor="#293c5b").pack(side="left", padx=(0,13))
        bar = tk.Frame(self, bg="#0e1729")
        bar.pack(fill="x", padx=22, pady=13)
        for text, handler in (("1 · Preview",self.preview),("2 · Apply changes",self.apply),("Export report",self.export)):
            tk.Button(bar, text=text, command=handler, padx=14, pady=7).pack(side="left", padx=(0,10))
        self.status = tk.StringVar(value="Select source and destination folders. Preview never changes files.")
        tk.Label(self, textvariable=self.status, bg="#0e1729", fg="#b5c9e8", anchor="w").pack(fill="x", padx=22)
        table_frame = tk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=22, pady=(10,22))
        self.columns = ["action","relative","source_size","target_size","source_mtime","target_mtime","reason"]
        self.table = ttk.Treeview(table_frame, columns=self.columns, show="headings", selectmode="extended")
        labels = ["Action","Filename","Source bytes","Target bytes","Source modified","Target modified","Rule evaluation"]
        widths = [85,225,105,105,150,150,300]
        for col, label, width in zip(self.columns, labels, widths):
            self.table.heading(col, text=label)
            self.table.column(col, width=width)
        scrollbar = ttk.Scrollbar(table_frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)

    def options(self):
        return Options(
            policy=self.vars["policy"].get(), match_by=self.vars["match_by"].get(),
            extension=self.vars["extension"].get(), min_size=max(0,int(self.vars["min_size"].get())),
            newer_by_seconds=max(0,float(self.vars["newer_by_seconds"].get())),
            **{k: v.get() for k,v in self.flags.items()})

    def preview(self):
        try:
            self.plan = scan(self.vars["source"].get(), self.vars["target"].get(), self.options())
            self.table.delete(*self.table.get_children())
            fmt = lambda t: datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S") if t is not None else "—"
            for index, item in enumerate(self.plan):
                self.table.insert("", "end", iid=str(index), values=(
                    item.action.upper(), item.relative, item.source_size,
                    item.target_size if item.target_size is not None else "—",
                    fmt(item.source_mtime), fmt(item.target_mtime), item.reason))
            counts = {k:sum(i.action == k for i in self.plan) for k in ("copy","replace","skip","conflict")}
            self.status.set("Preview only · " + " · ".join(f"{v} {k}" for k,v in counts.items()))
        except Exception as exc:
            self.plan = []
            messagebox.showerror("Scan failed", str(exc))

    def apply(self):
        if not self.plan:
            messagebox.showinfo("No plan", "Preview the folders first.")
            return
        selected_ids = self.table.selection()
        candidates = [self.plan[int(i)] for i in selected_ids] if selected_ids else self.plan
        candidates = [x for x in candidates if x.action in ("copy", "replace")]
        if not candidates:
            messagebox.showinfo("No actions", "There are no eligible changes.")
            return
        if not messagebox.askyesno("Confirm file changes", f"Apply {len(candidates)} changes?\nBackups enabled: {self.flags['backup'].get()}\nExisting files may be overwritten."):
            return
        try:
            results = execute(candidates, self.vars["source"].get(), self.vars["target"].get(), confirmation=True, backup=self.flags["backup"].get())
            errors = [r for r in results if r["status"] != "ok"]
            ok = len(results)-len(errors)
            self.status.set(f"Applied {ok} changes; {len(errors)} errors. Preview again to refresh.")
            if errors:
                messagebox.showwarning("Partial failure", "\n".join(f"{e['file']}: {e['message']}" for e in errors[:10]))
            else:
                messagebox.showinfo("Complete", f"{ok} file changes applied.")
        except Exception as exc:
            messagebox.showerror("Apply failed", str(exc))

    def export(self):
        if not self.plan:
            messagebox.showinfo("No plan", "Preview first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv"),("JSON","*.json")])
        if not path: return
        with open(path, "w", newline="", encoding="utf-8") as stream:
            if path.lower().endswith(".json"):
                json.dump([asdict(x) for x in self.plan],stream,indent=2)
            else:
                writer = csv.DictWriter(stream,fieldnames=list(asdict(self.plan[0])))
                writer.writeheader()
                for item in self.plan: writer.writerow(asdict(item))
        self.status.set("Exported report: " + path)

def main():
    App().mainloop()

if __name__ == "__main__":
    main()
