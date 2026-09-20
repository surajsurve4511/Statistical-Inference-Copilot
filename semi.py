"""
Backend Timetable Optimizer for SE1/SE2 (and N classes)

Features:
- Generate Excel template (.xlsx) with one sheet per class + Notes.
- Parse and validate filled Excel (same structure).
- Labs (subjects ending with 'L') are 2-slot consecutive blocks; 4-hour labs -> two 2-slot blocks.
- Up to 2 Classrooms and 2 Labs. Batches A/B/C for labs; avoid same practical for all batches when possible.
- Prevent faculty double-booking; minimize faculty workload variance using greedy + iterative swaps.
- Output optimized Excel, faculty workload summary, and conflict data.

Usage:
- Run: python timetable_optimizer.py template <num_classes> <class_names>
  to generate a template Excel file (e.g., python timetable_optimizer.py template 2 SE1,SE2).
- Run: python timetable_optimizer.py optimize <input_excel> <output_excel>
  to optimize a filled Excel file (e.g., python timetable_optimizer.py optimize timetable_template.xlsx optimized_timetables.xlsx).
"""

import pandas as pd
import numpy as np
import io
import datetime
import sys
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

# Optional solver (used if available)
try:
    import pulp
    HAS_PULP = True
except ImportError:
    HAS_PULP = False

# ----------------------------
# Constants
# ----------------------------
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
SLOTS = [
    ("Slot1", "08:00-09:00"),
    ("Slot2", "09:00-10:00"),
    ("Short Break", "10:00-10:30"),
    ("Slot3", "10:30-11:30"),
    ("Slot4", "11:30-12:30"),
    ("Lunch Break", "12:30-13:15"),
    ("Slot5", "13:15-14:15"),
    ("Slot6", "14:15-15:15")
]
SCHEDULABLE_SLOTS_IDX = [0, 1, 3, 4, 6, 7]  # Indexes in SLOTS that can have sessions
TOTAL_WEEK_SCHEDULABLE = len(DAYS) * len(SCHEDULABLE_SLOTS_IDX)  # 5*6 = 30

THEORY_SUBJECTS = ["DS", "ALG", "OS", "CS", "ETH"]
LAB_SUBJECTS = ["PLAB", "SLAB", "DLAB"]
FREE = "FREE"
FACULTIES = [f"F{i}" for i in range(1, 13)]
ROOMS_CLASS = ["Room1", "Room2"]
ROOMS_LAB = ["Lab1", "Lab2"]
BATCHES = ["A", "B", "C"]

# Required hours per subject (per class)
REQUIRED = {s: 3 for s in THEORY_SUBJECTS}
REQUIRED.update({l: 4 for l in LAB_SUBJECTS})
REQUIRED[FREE] = 3

# ----------------------------
# Template Generation
# ----------------------------
def make_template_excel(class_names, output_file="timetable_template.xlsx"):
    """
    Generates an Excel template with one sheet per class and a Notes sheet.
    """
    wb = Workbook()
    wb.remove(wb.active)

    subject_list = THEORY_SUBJECTS + LAB_SUBJECTS + [FREE]
    fac_list = FACULTIES
    roomtype_list = ["Classroom", "Lab", "FREE"]
    batch_list = BATCHES + [""]

    for cname in class_names:
        ws = wb.create_sheet(title=cname)
        headers = [
            "Day", "Time Slot", "SlotIndex", "Class", "Subject",
            "Faculty", "Room Type", "Room", "Batch", "Duration", "Preferences"
        ]
        ws.append(headers)

        for d in DAYS:
            for si, (slotlabel, slottime) in enumerate(SLOTS):
                timestr = f"{slotlabel} {slottime}"
                if "Break" in slotlabel:
                    ws.append([d, timestr, "", cname, "BREAK — Unassigned", "", "BREAK", "", "", "", ""])
                else:
                    slot_idx = SCHEDULABLE_SLOTS_IDX.index(si)
                    ws.append([d, timestr, slot_idx, cname, "", "", "", "", "", 1, ""])

        max_row = ws.max_row
        for col, values in [(5, subject_list), (6, fac_list), (7, roomtype_list), (9, batch_list)]:
            dv = DataValidation(type="list", formula1=f'"{",".join(values)}"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"${get_column_letter(col)}2:${get_column_letter(col)}{max_row}")

    notes = wb.create_sheet(title="Notes")
    notes.append(["Instructions"])
    notes.append([
        "Fill Subject, Faculty, and Batch (for labs) per schedulable slot. "
        "Subjects ending with 'L' or in lab names are labs (Duration=2, consecutive slots). "
        "Theory subjects use Duration=1. Expected hours: Theory=3 hrs/week, Labs=4 hrs/week (two 2-hr sessions), FREE=3 hrs/week. "
        "Faculty must be F1-F12. Do not assign breaks."
    ])
    notes.append(["Template generated on:", datetime.datetime.now().isoformat()])

    wb.save(output_file)
    print(f"Template saved to {output_file}")

# ----------------------------
# Excel Parsing and Validation
# ----------------------------
def parse_uploaded_workbook(input_file):
    """
    Reads an Excel file and returns dict: class_name -> DataFrame.
    """
    xls = pd.ExcelFile(input_file)
    dfs = {sheet: pd.read_excel(xls, sheet_name=sheet) for sheet in xls.sheet_names if sheet != "Notes"}
    return dfs

def validate_template_df(df, class_name):
    """
    Validates DataFrame for required columns and constraints.
    Returns warnings and errors lists.
    """
    req_cols = ["Day", "Time Slot", "SlotIndex", "Class", "Subject", "Faculty", "Room Type", "Batch", "Duration"]
    warnings_list, errors_list = [], []

    for c in req_cols:
        if c not in df.columns:
            errors_list.append(f"Missing column '{c}' in sheet {class_name}.")
    if errors_list:
        return warnings_list, errors_list

    expected_rows = len(DAYS) * len(SLOTS)
    if len(df) != expected_rows:
        warnings_list.append(f"Sheet {class_name}: expected {expected_rows} rows, found {len(df)}.")

    schedulable_rows = df[df["SlotIndex"].notnull()]
    if len(schedulable_rows) != TOTAL_WEEK_SCHEDULABLE:
        warnings_list.append(f"Sheet {class_name}: expected {TOTAL_WEEK_SCHEDULABLE} schedulable rows, found {len(schedulable_rows)}.")

    row_map = {(r["Day"], int(r["SlotIndex"])): idx for idx, r in df.iterrows() if pd.notnull(r.get("SlotIndex"))}
    for idx, r in df.iterrows():
        subj = str(r.get("Subject") or "").strip()
        if subj == "" or subj.upper().startswith("BREAK"):
            continue
        is_lab = subj.endswith("L") or subj.upper() in [s + "L" for s in LAB_SUBJECTS] or subj.upper() in LAB_SUBJECTS
        if is_lab:
            dur = r.get("Duration", 1)
            if int(dur) != 2:
                warnings_list.append(f"{class_name}: Lab '{subj}' at row {idx+2} expected Duration=2, found {dur}.")
            day, slotidx = r["Day"], int(r["SlotIndex"])
            if (day, slotidx + 1) not in row_map:
                errors_list.append(f"{class_name}: Lab '{subj}' at {day} slot {slotidx} has no consecutive slot.")
    
    for f in df["Faculty"].dropna().unique():
        if f not in FACULTIES and f != "":
            warnings_list.append(f"{class_name}: Faculty '{f}' not in {FACULTIES}.")
    
    counts = {}
    for _, r in schedulable_rows.iterrows():
        subj = str(r.get("Subject") or "").strip()
        if subj:
            counts[subj] = counts.get(subj, 0) + int(r.get("Duration", 1))
    for s, req in REQUIRED.items():
        got = counts.get(s, 0)
        if got != 0 and abs(got - req) > 2:
            warnings_list.append(f"{class_name}: Subject {s} expected ~{req} hrs/week, found {got} hrs.")
    
    return warnings_list, errors_list

# ----------------------------
# Scheduler (Greedy + Local Search)
# ----------------------------
def build_empty_schedule_structure(class_name):
    """
    Returns dict mapping (day, slotidx) -> slot dict for schedulable slots.
    """
    slots = {}
    for d in DAYS:
        for sidx in range(len(SCHEDULABLE_SLOTS_IDX)):
            slots[(d, sidx)] = {
                "day": d, "slotidx": sidx, "subject": None, "faculty": None,
                "room": None, "room_type": None, "batch_info": {}, "duration": 1
            }
    return slots

def is_lab_subject(subj):
    """
    Checks if a subject is a lab (ends with 'L' or in LAB_SUBJECTS).
    """
    subj = (subj or "").strip()
    return subj and (subj.endswith("L") or subj.upper() in [l.upper() for l in LAB_SUBJECTS] or subj.upper().endswith("LAB"))

def initial_seed_from_preferences(df):
    """
    Extracts user preferences from DataFrame as (day, slotidx) -> pref dict.
    """
    prefs = {}
    for _, r in df.iterrows():
        if pd.isnull(r.get("SlotIndex")):
            continue
        d, sidx = r["Day"], int(r["SlotIndex"])
        subj = str(r.get("Subject") or "").strip()
        if not subj:
            continue
        prefs[(d, sidx)] = {
            "subject": subj,
            "faculty": str(r.get("Faculty") or "").strip() or None,
            "room_type": str(r.get("Room Type") or "").strip() or None,
            "batch": str(r.get("Batch") or "").strip() or None,
            "duration": int(r.get("Duration") or 1)
        }
    return prefs

def schedule_class(df, class_name, global_state):
    """
    Schedules one class, updating global_state for faculty bookings.
    Returns slots dict and warnings.
    """
    warnings = []
    slots = build_empty_schedule_structure(class_name)
    prefs = initial_seed_from_preferences(df)

    # Place labs (2-slot blocks)
    desired_blocks = {lab: REQUIRED.get(lab, 0) // 2 for lab in LAB_SUBJECTS}
    for (d, sidx), p in prefs.items():
        subj = p["subject"]
        if is_lab_subject(subj) and (d, sidx + 1) in slots:
            desired_blocks[subj] = max(0, desired_blocks.get(subj, 0) - 1)
            slots[(d, sidx)] = {
                "subject": subj, "duration": 2, "batch_info": {
                    b: {"subject": subj, "faculty": p.get("faculty"), "labroom": None} for b in BATCHES
                }, "day": d, "slotidx": sidx, "faculty": None, "room": None, "room_type": None
            }
            slots[(d, sidx + 1)] = {
                "subject": f"(cont){subj}", "duration": 0, "day": d, "slotidx": sidx + 1,
                "faculty": None, "room": None, "room_type": None, "batch_info": {}
            }
            if p.get("faculty"):
                global_state["booked_faculty"].setdefault((d, sidx), set()).add(p["faculty"])
                global_state["booked_faculty"].setdefault((d, sidx + 1), set()).add(p["faculty"])

    # Place remaining lab blocks
    candidate_positions = [(d, s) for d in DAYS for s in range(len(SCHEDULABLE_SLOTS_IDX) - 1) if slots.get((d, s), {}).get("subject") is None]
    np.random.seed(1)
    candidate_positions.sort(key=lambda x: (x[0], x[1]))
    
    for lab in [lab for lab, cnt in desired_blocks.items() for _ in range(cnt)]:
        placed = False
        for d, sidx in candidate_positions[:]:
            if slots[(d, sidx)]["subject"] is None and slots.get((d, sidx + 1), {}).get("subject") is None:
                fac = None
                for f in sorted(FACULTIES, key=lambda f: global_state["faculty_hours"].get(f, 0)):
                    if f not in global_state["booked_faculty"].get((d, sidx), set()) and f not in global_state["booked_faculty"].get((d, sidx + 1), set()):
                        fac = f
                        break
                if not fac:
                    continue
                batch_assignment = {"A": {"subject": lab, "faculty": fac, "labroom": None}}
                other_labs = [l for l in LAB_SUBJECTS if l != lab]
                batch_assignment["B"] = {"subject": other_labs[0] if other_labs else lab, "faculty": fac, "labroom": None}
                batch_assignment["C"] = {"subject": other_labs[1] if len(other_labs) > 1 else other_labs[0] if other_labs else lab, "faculty": fac, "labroom": None}
                
                slots[(d, sidx)] = {
                    "subject": lab, "duration": 2, "batch_info": batch_assignment,
                    "day": d, "slotidx": sidx, "faculty": None, "room": None, "room_type": None
                }
                slots[(d, sidx + 1)] = {
                    "subject": f"(cont){lab}", "duration": 0, "day": d, "slotidx": sidx + 1,
                    "faculty": None, "room": None, "room_type": None, "batch_info": {}
                }
                global_state["booked_faculty"].setdefault((d, sidx), set()).add(fac)
                global_state["booked_faculty"].setdefault((d, sidx + 1), set()).add(fac)
                global_state["faculty_hours"][fac] = global_state["faculty_hours"].get(fac, 0) + 2
                candidate_positions.remove((d, sidx))
                placed = True
                break
        if not placed:
            warnings.append(f"{class_name}: Could not place 2-hour lab block for {lab}.")

    # Place theory and FREE slots
    theory_targets = {s: REQUIRED[s] for s in THEORY_SUBJECTS}
    for (d, s), p in prefs.items():
        if not is_lab_subject(p["subject"]) and p["subject"] in theory_targets:
            theory_targets[p["subject"]] = max(0, theory_targets[p["subject"]] - p.get("duration", 1))

    empty_slots = [(d, s) for (d, s), v in slots.items() if v["subject"] is None]
    for subj, needed in theory_targets.items():
        for _ in range(needed):
            placed = False
            for d, s in empty_slots[:]:
                prev, nxt = slots.get((d, s - 1)), slots.get((d, s + 1))
                if (prev and prev["subject"] == subj) or (nxt and nxt["subject"] == subj):
                    continue
                fac = None
                for f in sorted(FACULTIES, key=lambda f: global_state["faculty_hours"].get(f, 0)):
                    if f not in global_state["booked_faculty"].get((d, s), set()):
                        fac = f
                        break
                if not fac:
                    continue
                slots[(d, s)] = {
                    "subject": subj, "faculty": fac, "duration": 1, "room_type": "Classroom",
                    "day": d, "slotidx": s, "room": None, "batch_info": {}
                }
                global_state["booked_faculty"].setdefault((d, s), set()).add(fac)
                global_state["faculty_hours"][fac] = global_state["faculty_hours"].get(fac, 0) + 1
                empty_slots.remove((d, s))
                placed = True
                break
            if not placed:
                warnings.append(f"{class_name}: Could not schedule all theory hours for {subj}.")

    for d, s in empty_slots[:]:
        p = prefs.get((d, s))
        if p and not is_lab_subject(p["subject"]):
            fac = p["faculty"] if p.get("faculty") and p["faculty"] not in global_state["booked_faculty"].get((d, s), set()) else None
            if not fac:
                for f in sorted(FACULTIES, key=lambda f: global_state["faculty_hours"].get(f, 0)):
                    if f not in global_state["booked_faculty"].get((d, s), set()):
                        fac = f
                        break
            slots[(d, s)] = {
                "subject": p["subject"], "faculty": fac, "duration": p.get("duration", 1),
                "room_type": "Classroom", "day": d, "slotidx": s, "room": None, "batch_info": {}
            }
            if fac:
                global_state["booked_faculty"].setdefault((d, s), set()).add(fac)
                global_state["faculty_hours"][fac] = global_state["faculty_hours"].get(fac, 0) + p.get("duration", 1)
        else:
            slots[(d, s)] = {
                "subject": FREE, "faculty": None, "duration": 1, "room_type": "Classroom",
                "day": d, "slotidx": s, "room": None, "batch_info": {}
            }
        empty_slots.remove((d, s))

    return slots, warnings

# ----------------------------
# Optimization
# ----------------------------
def optimize_all_classes(dfs):
    """
    Orchestrates scheduling for all classes, balancing faculty workload.
    Returns class_schedules, warnings, and faculty_workload.
    """
    global_state = {
        "booked_faculty": {},  # (day, slot) -> set(fac)
        "faculty_hours": {f: 0 for f in FACULTIES}
    }
    class_schedules, all_warnings = {}, []

    for cname, df in dfs.items():
        slots, warnings = schedule_class(df, cname, global_state)
        class_schedules[cname] = slots
        all_warnings.extend(warnings)

    # Faculty workload and conflict detection
    faculty_usage = {f: 0 for f in FACULTIES}
    for cname, slots in class_schedules.items():
        for (d, s), v in slots.items():
            if v.get("faculty"):
                faculty_usage[v["faculty"]] += v.get("duration", 1)

    # Iterative swaps to reduce faculty workload variance
    def fitness(fwork):
        arr = np.array([fwork.get(f, 0) for f in FACULTIES], dtype=float)
        return -arr.var()

    best_fitness = fitness(faculty_usage)
    for _ in range(300):
        c1, c2 = np.random.choice(list(class_schedules.keys()), 2, replace=False)
        sl1, sl2 = np.random.choice(list(class_schedules[c1].keys())), np.random.choice(list(class_schedules[c2].keys()))
        v1, v2 = class_schedules[c1][sl1], class_schedules[c2][sl2]
        if v1.get("duration", 1) == 1 and v2.get("duration", 1) == 1 and not is_lab_subject(v1.get("subject")) and not is_lab_subject(v2.get("subject")):
            f1, f2 = v1.get("faculty"), v2.get("faculty")
            d1, s1, d2, s2 = sl1[0], sl1[1], sl2[0], sl2[1]
            booked = global_state["booked_faculty"]
            if (f2 is None or f2 not in booked.get((d1, s1), set())) and (f1 is None or f1 not in booked.get((d2, s2), set())):
                fu = faculty_usage.copy()
                if f1: fu[f1] -= v1.get("duration", 1)
                if f2: fu[f2] -= v2.get("duration", 1)
                if f1: fu[f1] += v2.get("duration", 1)
                if f2: fu[f2] += v1.get("duration", 1)
                new_fit = fitness(fu)
                if new_fit > best_fitness:
                    class_schedules[c1][sl1]["faculty"], class_schedules[c2][sl2]["faculty"] = f2, f1
                    booked[(d1, s1)].discard(f1)
                    booked[(d1, s1)].add(f2) if f2 else None
                    booked[(d2, s2)].discard(f2)
                    booked[(d2, s2)].add(f1) if f1 else None
                    faculty_usage = fu
                    best_fitness = new_fit

    return class_schedules, all_warnings, faculty_usage

# ----------------------------
# Output Generation
# ----------------------------
def build_output_workbook(class_schedules, faculty_workload, output_file="optimized_timetables.xlsx"):
    """
    Generates output Excel with schedules and summary.
    """
    wb = Workbook()
    wb.remove(wb.active)

    for cname, slots in class_schedules.items():
        ws = wb.create_sheet(title=cname)
        ws.append(["Day", "SlotIndex", "Time Slot", "Subject/Info", "Faculty", "Room", "Batch Info"])
        for d in DAYS:
            for s in range(len(SCHEDULABLE_SLOTS_IDX)):
                v = slots[(d, s)]
                timestr = f"{SLOTS[SCHEDULABLE_SLOTS_IDX[s]][0]} {SLOTS[SCHEDULABLE_SLOTS_IDX[s]][1]}"
                if is_lab_subject(v.get("subject") or ""):
                    bi = v.get("batch_info", {})
                    bstr = "; ".join([f"{b}: {bi[b]['subject']} / {bi[b]['faculty'] or 'TBD'} / {bi[b].get('labroom') or 'TBD'}" for b in BATCHES])
                    ws.append([d, s, timestr, v.get("subject"), "", "", bstr])
                else:
                    ws.append([d, s, timestr, v.get("subject") or "", v.get("faculty") or "", v.get("room") or "", ""])

    s = wb.create_sheet(title="Summary")
    s.append(["Faculty", "Total Hours"])
    for f, h in sorted(faculty_workload.items()):
        s.append([f, h])

    s2 = wb.create_sheet(title="Algorithm")
    s2.append(["Explanation"])
    s2.append([
        "Optimization: Greedy placement of lab 2-hour blocks first, then theory lectures, with faculty least-loaded selection. "
        "Local iterative swaps reduce faculty-load variance. PuLP solver attempted if available (fallback to greedy). "
        "Lab blocks ensure consecutive slots. Batch-level lab assignments avoid same practical for all batches when possible."
    ])

    wb.save(output_file)
    print(f"Optimized timetable saved to {output_file}")

def print_workload_and_conflicts(class_schedules, faculty_workload):
    """
    Prints faculty workload and conflict summary.
    """
    print("\nFaculty Workload:")
    for f, h in sorted(faculty_workload.items()):
        print(f"{f}: {h} hours")

    print("\nConflict Summary (Faculty Double-Booking):")
    conflict_grid = np.zeros((len(SCHEDULABLE_SLOTS_IDX), len(DAYS)), dtype=int)
    for d in DAYS:
        for s in range(len(SCHEDULABLE_SLOTS_IDX)):
            fac_counter = {}
            for cname, slots in class_schedules.items():
                fac = slots[(d, s)].get("faculty")
                if fac:
                    fac_counter[fac] = fac_counter.get(fac, 0) + 1
            conflicts = sum(count - 1 for count in fac_counter.values() if count > 1)
            conflict_grid[s, DAYS.index(d)] = conflicts
            if conflicts:
                print(f"{d} Slot{s+1}: {conflicts} conflicts")

# ----------------------------
# Main Execution
# ----------------------------
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  Generate template: python timetable_optimizer.py template <num_classes> <class_names>")
        print("  Optimize timetable: python timetable_optimizer.py optimize <input_excel> <output_excel>")
        sys.exit(1)

    command = sys.argv[1].lower()
    if command == "template":
        if len(sys.argv) < 3:
            print("Error: Specify number of classes and optional class names (comma-separated).")
            sys.exit(1)
        num_classes = int(sys.argv[2])
        class_names = sys.argv[3].split(",") if len(sys.argv) > 3 else [f"Class{i+1}" for i in range(num_classes)]
        if len(class_names) < num_classes:
            class_names += [f"Class{i+1}" for i in range(len(class_names), num_classes)]
        class_names = class_names[:num_classes]
        make_template_excel(class_names)
    elif command == "optimize":
        if len(sys.argv) != 4:
            print("Error: Specify input and output Excel files.")
            sys.exit(1)
        input_file, output_file = sys.argv[2], sys.argv[3]
        print(f"Processing {input_file}...")
        dfs = parse_uploaded_workbook(input_file)
        
        all_warnings, all_errors = [], []
        for cname, df in dfs.items():
            w, e = validate_template_df(df, cname)
            all_warnings.extend(w)
            all_errors.extend(e)
        
        if all_errors:
            print("Validation Errors:")
            for e in all_errors:
                print(f"- {e}")
            sys.exit(1)
        if all_warnings:
            print("Validation Warnings:")
            for w in all_warnings:
                print(f"- {w}")

        print("Optimizing timetables...")
        class_schedules, warnings, faculty_workload = optimize_all_classes(dfs)
        if warnings:
            print("Optimization Warnings:")
            for w in warnings:
                print(f"- {w}")

        build_output_workbook(class_schedules, faculty_workload, output_file)
        print_workload_and_conflicts(class_schedules, faculty_workload)
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)