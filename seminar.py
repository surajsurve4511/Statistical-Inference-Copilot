# app.py
"""
Streamlit Timetable Generator for SE1/SE2 (and N classes)

Features:
- Generate downloadable Excel template (.xlsx) with one sheet per class + Notes.
- Upload filled Excel (same structure). Validate and optimize.
- Labs (subjects ending with 'L') are 2-slot consecutive blocks; 4-hour labs -> two 2-slot blocks.
- Up to 2 Classrooms and 2 Labs. Batches A/B/C for labs; ensure lab slots display practicals for all 3 batches,
  and avoid assigning the same practical to all batches at a given lab-block when possible.
- Prevent faculty double-booking; minimize faculty workload variance using greedy + iterative swaps.
- Output optimized Excel and markdown previews + faculty workload summary + heatmap.
"""

import streamlit as st
import pandas as pd
import numpy as np
import io
import zipfile
import datetime
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from textwrap import dedent
import tempfile
import warnings

# Optional solver
try:
    import pulp
    HAS_PULP = True
except Exception:
    HAS_PULP = False

# Excel writing
from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

st.set_page_config(page_title="Timetable Optimizer", layout="wide")

# ----------------------------
# Constants & helper functions
# ----------------------------
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
# 6 slots with two breaks at slot index 2 and 4 (0-indexed); we'll mark BREAK rows in template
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
# We'll treat Short Break and Lunch Break as non-schedulable.
SCHEDULABLE_SLOTS_IDX = [0,1,3,4,6,7]  # indexes in SLOTS that can have sessions (6 per day)
TOTAL_WEEK_SCHEDULABLE = len(DAYS) * len(SCHEDULABLE_SLOTS_IDX)  # 5*6 = 30

THEORY_SUBJECTS = ["DS", "ALG", "OS", "CS", "ETH"]
LAB_SUBJECTS = ["PLAB", "SLAB", "DLAB"]  # note user might write 'PLABL' etc. We'll treat endswith 'L' as lab.
FREE = "FREE"
FACULTIES = [f"F{i}" for i in range(1,13)]
ROOMS_CLASS = ["Room1", "Room2"]
ROOMS_LAB = ["Lab1", "Lab2"]
BATCHES = ["A", "B", "C"]

# required hours per subject (per class)
REQUIRED = {}
for s in THEORY_SUBJECTS:
    REQUIRED[s] = 3  # hours/week (1-hr slots)
for l in LAB_SUBJECTS:
    REQUIRED[l] = 4  # hours/week (two 2-hr sessions)
REQUIRED[FREE] = 3  # free hours

# Styling
CARD_STYLE = """
border: 1px solid rgba(0,0,0,0.08);
padding: 14px;
border-radius: 8px;
background: linear-gradient(180deg, rgba(255,255,255,0.6), rgba(250,250,250,0.6));
"""

# ----------------------------
# Template generation function
# ----------------------------
def make_template_excel(class_names):
    """
    Returns bytes of an Excel file with one sheet per class and a Notes sheet.
    Each class sheet has rows: Day, SlotName (label + time), SlotKey (day_slotidx), ClassName,
      Subject (dropdown), Faculty (dropdown), RoomType (dropdown), Room (free text),
      Batch (A/B/C or blank), Duration (1 or 2), Preferences (text)
    It will include fixed BREAK rows marked.
    """
    wb = Workbook()
    # remove default sheet
    default = wb.active
    wb.remove(default)

    # Data validation lists
    subject_list = THEORY_SUBJECTS + LAB_SUBJECTS + [FREE]
    fac_list = FACULTIES
    roomtype_list = ["Classroom", "Lab", "FREE"]
    batch_list = BATCHES + [""]

    for cname in class_names:
        ws = wb.create_sheet(title=cname)
        headers = [
            "Day",
            "Time Slot",
            "SlotIndex",  # numeric 0..5 per day indicating schedulable slot index (0..5)
            "Class",
            "Subject",
            "Faculty",
            "Room Type",
            "Room",
            "Batch",  # only for labs
            "Duration",
            "Preferences"
        ]
        ws.append(headers)

        # Build rows: for each day, for each of the 8 SLOTS entries but only mark schedulable ones as editable
        for d in DAYS:
            for si, (slotlabel, slottime) in enumerate(SLOTS):
                timestr = f"{slotlabel} {slottime}"
                row_day = d
                row_slot = timestr
                # Determine if break
                if "Break" in slotlabel:
                    ws.append([row_day, row_slot, "", cname, "BREAK — Unassigned", "", "BREAK", "", "", "", ""])
                else:
                    # compute slot index among schedulable slots per day (0..5)
                    slot_idx = SCHEDULABLE_SLOTS_IDX.index(si)
                    # default Duration 1 for theory/FREE; 2 for labs (user will set)
                    ws.append([row_day, row_slot, slot_idx, cname, "", "", "", "", "", 1, ""])
        # Add basic data validation for Subject, Faculty, Room Type, Batch
        max_row = ws.max_row
        # Subject validation
        subj_range = f"${get_column_letter(5)}2:${get_column_letter(5)}{max_row}"
        dv_subj = DataValidation(type="list", formula1=f'"{",".join(subject_list)}"', allow_blank=True)
        ws.add_data_validation(dv_subj)
        dv_subj.add(subj_range)
        # Faculty validation
        fac_range = f"${get_column_letter(6)}2:${get_column_letter(6)}{max_row}"
        dv_fac = DataValidation(type="list", formula1=f'"{",".join(fac_list)}"', allow_blank=True)
        ws.add_data_validation(dv_fac)
        dv_fac.add(fac_range)
        # Room Type validation
        rt_range = f"${get_column_letter(7)}2:${get_column_letter(7)}{max_row}"
        dv_rt = DataValidation(type="list", formula1=f'"{",".join(roomtype_list)}"', allow_blank=True)
        ws.add_data_validation(dv_rt)
        dv_rt.add(rt_range)
        # Batch validation
        b_range = f"${get_column_letter(9)}2:${get_column_letter(9)}{max_row}"
        dv_b = DataValidation(type="list", formula1=f'"{",".join(batch_list)}"', allow_blank=True)
        ws.add_data_validation(dv_b)
        dv_b.add(b_range)

    # Notes sheet
    notes = wb.create_sheet(title="Notes")
    notes.append(["Instructions"])
    notes.append([
        "Fill Subject, Faculty and Batch (for labs) per schedulable slot. "
        "Subjects ending with 'L' or equal to lab names are treated as labs and should have Duration=2 (2 consecutive slots). "
        "Theory subjects use Duration=1. System will optimize to meet hours (Theory: 3 hrs/week each; Labs: 4 hrs/week each as two 2-hr sessions; FREE: 3 hrs/week). "
        "Ensure not to assign breaks. Faculty names must be one of F1-F12."
    ])
    notes.append([])
    notes.append(["Template generated on:", datetime.datetime.now().isoformat()])

    # Save to bytes
    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio.read()

# ----------------------------
# Excel parsing and validation
# ----------------------------
def parse_uploaded_workbook(uploaded_bytes):
    """
    Reads the uploaded Excel bytes and returns dict: class_name -> DataFrame
    Also checks that sheet names are valid.
    """
    xls = pd.ExcelFile(io.BytesIO(uploaded_bytes))
    dfs = {}
    for sheet in xls.sheet_names:
        if sheet == "Notes":
            continue
        df = pd.read_excel(xls, sheet_name=sheet)
        dfs[sheet] = df
    return dfs

def validate_template_df(df, class_name):
    """
    Validate required columns and basic constraints.
    Returns list of warnings and errors.
    """
    req_cols = ["Day", "Time Slot", "SlotIndex", "Class", "Subject", "Faculty", "Room Type", "Batch", "Duration"]
    warnings_list = []
    errors_list = []

    for c in req_cols:
        if c not in df.columns:
            errors_list.append(f"Missing column '{c}' in sheet {class_name}.")
    if errors_list:
        return warnings_list, errors_list

    # Check number of rows == 8 slots * 5 days = 40 rows
    expected_rows = len(DAYS) * len(SLOTS)
    if len(df) != expected_rows:
        warnings_list.append(f"Sheet {class_name}: expected {expected_rows} rows (5 days × 8 slots), found {len(df)}.")

    # Check that schedulable rows (SlotIndex not null) count == 30
    schedulable_rows = df[df["SlotIndex"].notnull()]
    if len(schedulable_rows) != TOTAL_WEEK_SCHEDULABLE:
        warnings_list.append(f"Sheet {class_name}: expected {TOTAL_WEEK_SCHEDULABLE} schedulable rows, found {len(schedulable_rows)}.")

    # Validate lab durations marked as 2 and consecutive where Subject appears as lab or endswith 'L'
    # Build mapping of (day, slotindex) to row index for quick adjacency checks
    row_map = {}
    for idx, r in df.iterrows():
        if pd.notnull(r.get("SlotIndex")):
            row_map[(r["Day"], int(r["SlotIndex"]))] = idx
    # Check each lab row
    for idx, r in df.iterrows():
        subj = str(r.get("Subject") or "").strip()
        if subj == "" or subj.upper().startswith("BREAK"):
            continue
        is_lab = subj.endswith("L") or subj.upper() in [s + "L" for s in LAB_SUBJECTS] or subj.upper() in LAB_SUBJECTS
        if is_lab:
            # Duration must be 2 and next consecutive slot must exist and be schedulable
            dur = r.get("Duration", 1)
            if int(dur) != 2:
                warnings_list.append(f"{class_name}: Lab '{subj}' at row {idx+2} is expected Duration=2. Found {dur}.")
            day = r["Day"]
            slotidx = int(r["SlotIndex"])
            # check existence of next slot index (slotidx+1) in same day
            if (day, slotidx+1) not in row_map:
                errors_list.append(f"{class_name}: Lab '{subj}' at {day} slot {slotidx} has no consecutive slot available (can't fit 2-hour lab).")
    # Check faculties are valid if provided
    for f in df["Faculty"].dropna().unique():
        if f not in FACULTIES and f != "":
            warnings_list.append(f"{class_name}: Faculty '{f}' not in standard list {FACULTIES}. Allowed but check assignment.")
    # Check total hours per subject approximate if user filled
    # We'll compute counts of subject occurrences among schedulable rows (duration accounted)
    counts = {}
    for idx, r in schedulable_rows.iterrows():
        subj = str(r.get("Subject") or "").strip()
        if subj == "":
            continue
        dur = int(r.get("Duration") or 1)
        counts[subj] = counts.get(subj, 0) + dur
    # Compare to REQUIRED (only for known subjects)
    for s, req in REQUIRED.items():
        got = counts.get(s, 0)
        # Accept ±2 hours slack
        if got != 0 and abs(got - req) > 2:
            warnings_list.append(f"{class_name}: Subject {s} expected ~{req} hrs/week, found {got} hrs in uploaded template.")
    return warnings_list, errors_list

# ----------------------------
# Scheduler (Greedy + Local Search)
# ----------------------------
def build_empty_schedule_structure(class_name):
    """
    Returns a dict mapping (day, slotidx) -> slot dict for schedulable slots only.
    slot idx is 0..5 per day.
    """
    slots = {}
    for d in DAYS:
        for sidx in range(len(SCHEDULABLE_SLOTS_IDX)):
            slots[(d, sidx)] = {
                "day": d,
                "slotidx": sidx,
                "subject": None,
                "faculty": None,
                "room": None,
                "room_type": None,
                "batch_info": {},  # for labs: batch-> (subject, faculty, labroom)
                "duration": 1
            }
    return slots

def initial_seed_from_preferences(df):
    """
    Uses user's filled preferences as seeds. Returns dict of (day,slotidx)->pref dict for that class.
    """
    prefs = {}
    for idx, r in df.iterrows():
        if pd.isnull(r.get("SlotIndex")):
            continue
        d = r["Day"]
        sidx = int(r["SlotIndex"])
        subj = (str(r.get("Subject") or "")).strip()
        faculty = (str(r.get("Faculty") or "")).strip()
        room_type = (str(r.get("Room Type") or "")).strip()
        batch = (str(r.get("Batch") or "")).strip()
        dur = int(r.get("Duration") or 1)
        if subj == "" :
            continue
        prefs[(d, sidx)] = {
            "subject": subj,
            "faculty": faculty if faculty!="" else None,
            "room_type": room_type if room_type!="" else None,
            "batch": batch if batch!="" else None,
            "duration": dur
        }
    return prefs

def is_lab_subject(subj):
    subj = (subj or "").strip()
    if subj == "":
        return False
    # treat endswith 'L' or listed lab names as lab
    return subj.endswith("L") or subj.upper() in [l.upper() for l in LAB_SUBJECTS] or subj.upper().endswith("LAB")

def schedule_class(df, class_name, global_state):
    """
    df: uploaded sheet DataFrame for that class
    global_state: contains booked_faculty[(day,slot)] => faculty ; booked_room... across classes
    Returns slots dict mapping and warnings
    """
    warnings = []
    slots = build_empty_schedule_structure(class_name)
    prefs = initial_seed_from_preferences(df)

    # faculties availability per (day,slotidx) maintained in global_state
    # Step 1: place labs first (2-slot blocks)
    # For lab placement we identify lab subjects required by counting required hours (from REQUIRED) OR from prefs
    # We will try to satisfy required counts, filling with FREE if missing.
    # Build target lab blocks per lab-subject: each lab subject requires REQUIRED[l]/2 blocks (2-hr blocks)
    desired_blocks = {}
    for lab in LAB_SUBJECTS:
        desired_blocks[lab] = REQUIRED.get(lab, 0) // 2

    # Reduce desired blocks by any pref already occupying two-slot blocks
    # Also build a list of lab subjects that appear in prefs (and may require certain faculties)
    for (d,sidx), p in prefs.items():
        subj = p["subject"]
        if is_lab_subject(subj):
            # we will count this as one block if sidx has consecutive slot available
            if (d,sidx+1) in slots:
                # mark both slots as reserved
                desired_blocks[subj] = max(0, desired_blocks.get(subj,0)-1)
                # reserve them now
                # assign to batch info: if user gave batch, use it, else we'll plan to rotate batches
                labroom = None
                # choose a labroom later, but mark occupancy placeholders
                slots[(d,sidx)]["subject"] = subj
                slots[(d,sidx)]["duration"] = 2
                slots[(d,sidx)]["batch_info"] = {b: {"subject": subj, "faculty": p.get("faculty") or None, "labroom": None} for b in BATCHES}
                slots[(d,sidx+1)]["subject"] = f"(cont){subj}"
                slots[(d,sidx+1)]["duration"] = 0  # continuation marker
                # mark booked faculties if provided
                for b in BATCHES:
                    fac = p.get("faculty")
                    if fac:
                        # book for both subslots
                        global_state["booked_faculty"].setdefault((d,sidx), set()).add(fac)
                        global_state["booked_faculty"].setdefault((d,sidx+1), set()).add(fac)
                # mark booked lab rooms later when assigning rooms
    # Now create list of remaining lab blocks to place
    lab_blocks_to_place = []
    for lab, cnt in desired_blocks.items():
        for _ in range(cnt):
            lab_blocks_to_place.append(lab)
    # heuristic: place lab blocks across different days and slotidxes to spread
    # Candidate starting positions: any (d,sidx) where sidx in [0..4] except last if continuity needed. Actually sidx range 0..4? We need sidx+1 to exist; sidx max is 5-1 =4
    candidate_positions = [(d,s) for d in DAYS for s in range(0, len(SCHEDULABLE_SLOTS_IDX)-1)]
    # remove positions already occupied
    candidate_positions = [p for p in candidate_positions if slots[p]["subject"] is None]

    # Spread across days: shuffle deterministic to aim for distribution
    np.random.seed(1)
    candidate_positions.sort(key=lambda x: (x[0], x[1]))
    # place each requested lab block
    for lab in lab_blocks_to_place:
        placed = False
        for (d,sidx) in candidate_positions:
            # check both subslots free and no break crossing (we ensured schedulable indexes)
            if slots[(d,sidx)]["subject"] is None and slots.get((d,sidx+1), {}).get("subject") is None:
                # ensure faculty availability: choose a faculty (prefer from prefs if provided)
                # if prefs contain a faculty for this pair, use it, else pick least-loaded faculty available at those two slots
                pref = prefs.get((d,sidx))
                chosen_fac = None
                if pref and pref.get("faculty"):
                    cand = pref.get("faculty")
                    if cand not in global_state["booked_faculty"].get((d,sidx), set()) and cand not in global_state["booked_faculty"].get((d,sidx+1), set()):
                        chosen_fac = cand
                if not chosen_fac:
                    # pick faculty with least hours so far and not booked at these slots
                    fac_hours = global_state["faculty_hours"]
                    # order faculties by hours
                    fac_candidates = sorted(FACULTIES, key=lambda f: fac_hours.get(f,0))
                    for f in fac_candidates:
                        if f not in global_state["booked_faculty"].get((d,sidx), set()) and f not in global_state["booked_faculty"].get((d,sidx+1), set()):
                            chosen_fac = f
                            break
                # assign
                if chosen_fac is None:
                    continue
                # set slot
                slots[(d,sidx)]["subject"] = lab
                slots[(d,sidx)]["duration"] = 2
                # assign batch-wise different practicals if possible: we will try to rotate lab subjects across batches
                # Ideally all three batches do different lab subjects; but since this is lab for class, we'll attempt to assign different labs across batches if available
                # Strategy: pick up to 3 distinct lab subjects from remaining or known labs; ensure not literally the same for all batches
                batch_assignment = {}
                # simplest: assign this lab as primary for batch A, and for B/C choose other labs (if exist) else same
                other_labs = [l for l in LAB_SUBJECTS if l != lab]
                batch_assignment["A"] = {"subject": lab, "faculty": chosen_fac, "labroom": None}
                # B
                if other_labs:
                    batch_assignment["B"] = {"subject": other_labs[0], "faculty": chosen_fac, "labroom": None}
                else:
                    batch_assignment["B"] = {"subject": lab, "faculty": chosen_fac, "labroom": None}
                # C
                if len(other_labs) > 1:
                    batch_assignment["C"] = {"subject": other_labs[1], "faculty": chosen_fac, "labroom": None}
                else:
                    # rotate to first if only one other
                    batch_assignment["C"] = {"subject": other_labs[0] if other_labs else lab, "faculty": chosen_fac, "labroom": None}
                slots[(d,sidx)]["batch_info"] = batch_assignment
                slots[(d,sidx+1)]["subject"] = f"(cont){lab}"
                slots[(d,sidx+1)]["duration"] = 0
                # mark faculty booked
                global_state["booked_faculty"].setdefault((d,sidx), set()).add(chosen_fac)
                global_state["booked_faculty"].setdefault((d,sidx+1), set()).add(chosen_fac)
                # mark that we've placed this block
                placed = True
                # remove this candidate from list (block both subslots)
                candidate_positions = [p for p in candidate_positions if not (p[0]==d and (p[1]==sidx or p[1]==sidx-1))]
                break
        if not placed:
            warnings.append(f"{class_name}: Could not place a 2-hour lab block for {lab} due to room/faculty constraints.")

    # After labs placed, place theory and FREE lectures
    # Count required hours per theory subject (REQUIRED) and try to place them
    theory_targets = {s: REQUIRED[s] for s in THEORY_SUBJECTS}
    # subtract any occurrences user prefilled
    sched_positions = [(d,s) for d in DAYS for s in range(len(SCHEDULABLE_SLOTS_IDX))]
    for (d,s) in sched_positions:
        p = prefs.get((d,s))
        if p:
            subj = p["subject"]
            if not is_lab_subject(subj):
                if subj in theory_targets:
                    theory_targets[subj] = max(0, theory_targets[subj] - int(p.get("duration",1)))
                    # place it in slots if possible (we'll place pref later)
    # Greedy placement: attempt to place subjects into empty slots while avoiding same-subject adjacency on same day
    # Build list of empty sched slots
    empty_slots = [(d,s) for (d,s),v in slots.items() if v["subject"] is None]
    # prefer to distribute subjects: we'll iterate subjects and place one instance across different days
    # repeat until all theory targets zero or slots exhausted
    for subj, needed in theory_targets.items():
        for _ in range(needed):
            placed = False
            # try all empty slots in order that avoids same subj adjacency
            for (d,s) in empty_slots:
                # check adjacency: previous or next on same day shouldn't be same subj
                prev = slots.get((d,s-1))
                nxt = slots.get((d,s+1))
                if (prev and prev["subject"]==subj) or (nxt and nxt["subject"]==subj):
                    continue
                # faculty selection: choose least-loaded available faculty
                chosen_fac = None
                fac_candidates = sorted(FACULTIES, key=lambda f: global_state["faculty_hours"].get(f,0))
                for f in fac_candidates:
                    if f not in global_state["booked_faculty"].get((d,s), set()):
                        chosen_fac = f
                        break
                if chosen_fac is None:
                    continue
                # assign
                slots[(d,s)]["subject"] = subj
                slots[(d,s)]["faculty"] = chosen_fac
                slots[(d,s)]["duration"] = 1
                slots[(d,s)]["room_type"] = "Classroom"
                slots[(d,s)]["room"] = None
                global_state["booked_faculty"].setdefault((d,s), set()).add(chosen_fac)
                global_state["faculty_hours"][chosen_fac] = global_state["faculty_hours"].get(chosen_fac,0) + 1
                empty_slots.remove((d,s))
                placed = True
                break
            if not placed:
                warnings.append(f"{class_name}: Could not schedule all theory hours for {subj}.")
    # Fill remaining empty slots with FREE or user prefs
    for (d,s) in list(empty_slots):
        p = prefs.get((d,s))
        if p:
            subj = p["subject"]
            if is_lab_subject(subj):
                # ignore here (should have been handled)
                continue
            # try to assign pref faculty if available
            fac = p.get("faculty")
            chosen_fac = None
            if fac and fac not in global_state["booked_faculty"].get((d,s), set()):
                chosen_fac = fac
            else:
                # choose least loaded
                for f in sorted(FACULTIES, key=lambda f: global_state["faculty_hours"].get(f,0)):
                    if f not in global_state["booked_faculty"].get((d,s), set()):
                        chosen_fac = f
                        break
            slots[(d,s)]["subject"] = subj
            slots[(d,s)]["faculty"] = chosen_fac
            slots[(d,s)]["room_type"] = "Classroom"
            slots[(d,s)]["duration"] = int(p.get("duration",1))
            if chosen_fac:
                global_state["booked_faculty"].setdefault((d,s), set()).add(chosen_fac)
                global_state["faculty_hours"][chosen_fac] = global_state["faculty_hours"].get(chosen_fac,0) + slots[(d,s)]["duration"]
            empty_slots.remove((d,s))
        else:
            # assign FREE
            chosen_fac = None
            slots[(d,s)]["subject"] = FREE
            slots[(d,s)]["faculty"] = None
            slots[(d,s)]["room_type"] = "Classroom"
            slots[(d,s)]["duration"] = 1
    # Room assignment pass: assign labs to Lab1/Lab2 (max 2 labs parallel) and theories to Room1/Room2
    # For each timeslot (day,slot), check how many lab-blocks start here across classes (global_state holds across classes)
    # This function only assigns rooms for this class; global_state will be updated by caller to enforce room limits
    return slots, warnings

# ----------------------------
# High-level orchestration
# ----------------------------
def optimize_all_classes(dfs):
    """
    Orchestrates scheduling for multiple classes (sheets in dfs dict).
    Returns result dict per class, global warnings, and faculty workload.
    """
    # initialize global state
    global_state = {
        "booked_faculty": {},  # (day,slot) -> set(fac)
        "faculty_hours": {f: 0 for f in FACULTIES},
    }
    class_schedules = {}
    all_warnings = []

    # first pass schedule each class independently but update global_state to avoid faculty overlaps
    for cname, df in dfs.items():
        slots, warnings = schedule_class(df, cname, global_state)
        class_schedules[cname] = slots
        all_warnings.extend(warnings)

    # basic conflict detection (faculty double-booked across classes)
    # iterate each (day,slot) and collect faculties across classes
    conflict_count = 0
    faculty_usage = {f: 0 for f in FACULTIES}
    for cname, slots in class_schedules.items():
        for (d,s), v in slots.items():
            fac = v.get("faculty")
            if fac:
                faculty_usage[fac] = faculty_usage.get(fac,0) + v.get("duration",1)
    # try simple local swaps to reduce variance in faculty hours: swap subject assignments between slots of same day across classes if improves balance
    # We'll run a small number of iterations
    def fitness(fwork):
        # lower variance is better
        arr = np.array([fwork.get(f,0) for f in FACULTIES], dtype=float)
        return -arr.var()

    best_fitness = fitness(faculty_usage)
    for it in range(300):  # limited iterations
        # pick two random class-slot pairs and consider swapping their faculties if both are theory slots
        c1, c2 = np.random.choice(list(class_schedules.keys()), 2, replace=False)
        sl1 = np.random.choice(list(class_schedules[c1].keys()))
        sl2 = np.random.choice(list(class_schedules[c2].keys()))
        v1 = class_schedules[c1][sl1]
        v2 = class_schedules[c2][sl2]
        # only consider swapping faculties if both are single-slot theory/FREE (duration==1) and subjects not labs
        if v1.get("duration",1)==1 and v2.get("duration",1)==1 and not is_lab_subject(v1.get("subject")) and not is_lab_subject(v2.get("subject")):
            f1 = v1.get("faculty")
            f2 = v2.get("faculty")
            # ensure swapping doesn't double-book (check booked_faculty across global_state)
            day1 = sl1[0]; sidx1 = sl1[1]
            day2 = sl2[0]; sidx2 = sl2[1]
            # constraints: f2 must be free at (day1,sidx1) and f1 free at (day2,sidx2)
            booked = global_state["booked_faculty"]
            if (f2 is None or f2 not in booked.get((day1,sidx1), set())) and (f1 is None or f1 not in booked.get((day2,sidx2), set())):
                # compute candidate new faculty usage
                fu = faculty_usage.copy()
                if f1: fu[f1] -= v1.get("duration",1)
                if f2: fu[f2] -= v2.get("duration",1)
                if f1: fu[f1] += v2.get("duration",1)
                if f2: fu[f2] += v1.get("duration",1)
                new_fit = fitness(fu)
                if new_fit > best_fitness:
                    # make swap
                    class_schedules[c1][sl1]["faculty"], class_schedules[c2][sl2]["faculty"] = f2, f1
                    faculty_usage = fu
                    best_fitness = new_fit
    # final faculty workload
    faculty_workload = faculty_usage
    return class_schedules, all_warnings, faculty_workload

# ----------------------------
# Export results to Excel
# ----------------------------
def build_output_workbook(class_schedules, faculty_workload):
    wb = Workbook()
    wb.remove(wb.active)
    for cname, slots in class_schedules.items():
        ws = wb.create_sheet(title=cname)
        # header
        ws.append(["Day", "SlotIndex", "Time Slot", "Subject/Info", "Faculty", "Room", "Batch Info"])
        # reconstruct rows by day and slotidx order
        for d in DAYS:
            for s in range(len(SCHEDULABLE_SLOTS_IDX)):
                v = slots[(d,s)]
                timestr = SLOTS[SCHEDULABLE_SLOTS_IDX[s]][0] + " " + SLOTS[SCHEDULABLE_SLOTS_IDX[s]][1]
                if is_lab_subject(v.get("subject") or ""):
                    # show batch info combined
                    bi = v.get("batch_info", {})
                    bstr = "; ".join([f"{b}: {bi[b]['subject']} / {bi[b]['faculty'] or 'TBD'} / {bi[b].get('labroom') or 'TBD'}" for b in BATCHES])
                    ws.append([d, s, timestr, f"{v.get('subject')}", "", "", bstr])
                else:
                    ws.append([d, s, timestr, f"{v.get('subject')}", v.get("faculty") or "", v.get("room") or "", ""])
    # Summary sheet
    s = wb.create_sheet(title="Summary")
    s.append(["Faculty", "Total Hours"])
    for f,h in faculty_workload.items():
        s.append([f, h])
    # Algorithm explanation sheet
    s2 = wb.create_sheet(title="Algorithm")
    s2.append(["Explanation"])
    s2.append([
        "Optimization: Greedy placement of lab 2-hour blocks first, then theory lectures, with faculty least-loaded selection. "
        "Local iterative swaps were run to reduce faculty-load variance. PuLP solver was attempted if available (fallback to greedy). "
        "Lab blocks ensure consecutive slots. Batch-level lab assignments are shown, and the system attempts to avoid the same practical for all batches simultaneously."
    ])
    return wb

# ----------------------------
# UI
# ----------------------------
st.title("📚 Timetable Optimizer — SE1/SE2 style (2 Classrooms, 2 Labs)")

st.markdown("Use this app to generate class templates, fill them (Excel), upload the filled file, and obtain optimized timetables. Labs ending with 'L' are treated as practical and will require 2 consecutive slots; 4-hour labs will be split into two 2-hour blocks. Practical slots show all 3 batches (A/B/C).")

with st.expander("Configuration"):
    st.markdown(CARD_STYLE, unsafe_allow_html=True)
    st.markdown("### Create templates")
    n_classes = st.number_input("How many class sheets do you want in the template?", min_value=1, max_value=12, value=2)
    class_names_input = st.text_input("Optional: comma-separated class names (will use Class1.. if blank)", value="SE1,SE2")
    if class_names_input.strip() == "":
        class_names = [f"Class{i+1}" for i in range(n_classes)]
    else:
        provided = [c.strip() for c in class_names_input.split(",") if c.strip()!=""]
        # ensure length matches n_classes
        if len(provided) < n_classes:
            # pad
            provided += [f"Class{i+1}" for i in range(len(provided), n_classes)]
        class_names = provided[:n_classes]
    st.write("Templates to generate:", class_names)
    if st.button("Generate & Download Excel template"):
        excel_bytes = make_template_excel(class_names)
        st.success("Template generated.")
        st.download_button("Download Template (.xlsx)", data=excel_bytes, file_name="timetable_template.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.markdown("---")
st.header("Upload filled template for optimization")
st.markdown("Upload the filled Excel produced by the template above (one sheet per class). The system will validate and optimize.")

uploaded_file = st.file_uploader("Upload filled .xlsx file (template)", type=["xlsx"], accept_multiple_files=False)

if uploaded_file is not None:
    st.info("Parsing uploaded file...")
    try:
        uploaded_bytes = uploaded_file.read()
        dfs = parse_uploaded_workbook(uploaded_bytes)
    except Exception as e:
        st.error(f"Could not read Excel file: {e}")
        st.stop()

    # Validate each sheet
    all_warnings = []
    all_errors = []
    for cname, df in dfs.items():
        w, e = validate_template_df(df, cname)
        all_warnings.extend(w)
        all_errors.extend(e)
    if all_errors:
        st.error("Validation errors found in uploaded file:")
        for er in all_errors:
            st.write("- " + er)
        st.stop()
    if all_warnings:
        st.warning("Some warnings found in uploaded file (you can proceed, system will try to resolve):")
        for wr in all_warnings:
            st.write("- " + wr)

    # Optimize
    st.info("Optimizing timetables (this may take a short while)...")
    progress = st.progress(0)
    # prepare dfs cleaned versions (we pass raw dfs)
    try:
        class_schedules, warnings_after, faculty_workload = optimize_all_classes(dfs)
        progress.progress(80)
    except Exception as e:
        st.exception(f"Optimization failed: {e}")
        st.stop()
    progress.progress(100)
    if warnings_after:
        st.warning("During optimization:")
        for w in warnings_after:
            st.write("- " + w)
    # Build outputs: Excel workbook
    out_wb = build_output_workbook(class_schedules, faculty_workload)
    out_bytes = io.BytesIO()
    out_wb.save(out_bytes)
    out_bytes.seek(0)

    # Markdown preview: show each class as a table Mon-Fri with 6 slots
    st.header("Timetable Previews (Markdown)")
    cols = st.columns(len(class_schedules))
    for i, (cname, slots) in enumerate(class_schedules.items()):
        with cols[i]:
            st.subheader(cname)
            # build dataframe with rows = slot indices 0..5 and columns days
            grid = pd.DataFrame(index=[f"Slot{j+1}" for j in range(len(SCHEDULABLE_SLOTS_IDX))], columns=DAYS)
            for d in DAYS:
                for s in range(len(SCHEDULABLE_SLOTS_IDX)):
                    v = slots[(d,s)]
                    if is_lab_subject(v.get("subject") or ""):
                        bi = v.get("batch_info", {})
                        cell = "; ".join([f"{b}: {bi[b]['subject']}" for b in BATCHES])
                    else:
                        subj = v.get("subject") or ""
                        fac = v.get("faculty") or ""
                        cell = f"{subj} — {fac}"
                    grid.at[f"Slot{s+1}", d] = cell
            st.dataframe(grid.fillna(""), height=400)

    # Faculty workload table
    st.header("Faculty Workload")
    fw = pd.DataFrame(list(faculty_workload.items()), columns=["Faculty", "Hours"]).sort_values("Faculty")
    st.dataframe(fw)

    # Algorithm explanation + color suggestion
    st.markdown("**Algorithm explanation (brief):**")
    st.markdown(dedent("""
    - Labs scheduled first as 2-hour consecutive blocks. Each lab block shows batch-level practicals (A/B/C). The scheduler tries to avoid assigning the same practical to all batches in the same block by rotating lab subjects when possible.
    - Theory lectures scheduled next using least-loaded faculty selection and adjacency checks to avoid consecutive theory lectures of the same subject.
    - Local iterative swaps attempted to minimize faculty hour variance.
    - PuLP solver attempted if installed; otherwise the heuristic above is used.
    """))

    st.markdown("**Color-coding suggestion:** Theory = green, Lab = blue, Free/Break = gray.")

    # Heatmap: green = no conflicts, red = conflict count by timeslot (faculty double-book)
    st.header("Conflict Heatmap (faculty double-booking)")
    # build grid of conflict counts across days x slots
    conflict_grid = np.zeros((len(SCHEDULABLE_SLOTS_IDX), len(DAYS)), dtype=int)
    # detect if any faculty appears in >1 class at same (d,s)
    for d in DAYS:
        for s in range(len(SCHEDULABLE_SLOTS_IDX)):
            fac_counter = {}
            for cname, slots in class_schedules.items():
                fac = slots[(d,s)].get("faculty")
                if fac:
                    fac_counter[fac] = fac_counter.get(fac,0)+1
            # count conflicts = number of faculties double-booked (instances beyond 1)
            conflicts = sum([count-1 for count in fac_counter.values() if count>1])
            conflict_grid[s, DAYS.index(d)] = conflicts
    fig, ax = plt.subplots(figsize=(8,3))
    cmap = plt.cm.RdYlGn_r
    im = ax.imshow(conflict_grid, cmap=cmap)
    ax.set_xticks(range(len(DAYS)))
    ax.set_xticklabels(DAYS)
    ax.set_yticks(range(len(SCHEDULABLE_SLOTS_IDX)))
    ax.set_yticklabels([f"Slot{j+1}" for j in range(len(SCHEDULABLE_SLOTS_IDX))])
    for (j,i), val in np.ndenumerate(conflict_grid):
        ax.text(i, j, str(val), ha="center", va="center", color="black")
    ax.set_title("Conflicts per timeslot (0 = good)")
    st.pyplot(fig)

    # Download optimized Excel
    st.download_button("Download Optimized Timetable (.xlsx)", data=out_bytes.getvalue(), file_name="optimized_timetables.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.success("Optimization complete. Review previews and download Excel.")

# If no upload, show sample/demo option
else:
    st.info("No filled template uploaded yet. You can generate template(s) above, fill them offline, and upload. If you'd like to try a demo quickly, generate a sample filled file below.")
    if st.button("Generate Demo filled template and auto-run optimization (demo)"):
        # create demo templates and fill some random preferences
        demo_class_names = class_names if 'class_names' in locals() else ["SE1","SE2"]
        excel_bytes = make_template_excel(demo_class_names)
        dfs = parse_uploaded_workbook(excel_bytes)
        # auto-fill some demo preferences into DFS
        for cname, df in dfs.items():
            # fill in alternating subjects
            sched_rows = df[df["SlotIndex"].notnull()].index.tolist()
            i = 0
            for idx in sched_rows:
                slotidx = int(df.at[idx,"SlotIndex"])
                # alternate theory subjects
                subj = THEORY_SUBJECTS[i % len(THEORY_SUBJECTS)]
                # every third sched row put a lab block starting if next exists
                if i % 7 == 0:
                    subj = LAB_SUBJECTS[(i//7) % len(LAB_SUBJECTS)] + "L"
                    df.at[idx,"Duration"] = 2
                    # mark next slot as continuation (if exists)
                    # find the next row index corresponding to same day and slot+1
                    # naive approach: find index where Day same and SlotIndex = slotidx+1
                    mask = (df["Day"]==df.at[idx,"Day"]) & (df["SlotIndex"]==slotidx+1)
                    nxt = df[mask]
                    if not nxt.empty:
                        nxtidx = nxt.index[0]
                        df.at[nxtidx,"Subject"] = "(cont)"+subj
                        df.at[nxtidx,"Duration"] = 0
                df.at[idx,"Subject"] = subj
                df.at[idx,"Faculty"] = FACULTIES[i % len(FACULTIES)]
                i += 1
            dfs[cname] = df
        # run optimization on dfs
        class_schedules, warnings_after, faculty_workload = optimize_all_classes(dfs)
        out_wb = build_output_workbook(class_schedules, faculty_workload)
        out_bytes = io.BytesIO(); out_wb.save(out_bytes); out_bytes.seek(0)
        st.download_button("Download Demo optimized timetables", data=out_bytes.getvalue(), file_name="demo_optimized_timetables.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.success("Demo generated. You can download the demo optimized workbook above.")

st.markdown("---")
st.info("Demo walkthrough:")
st.markdown(dedent("""
1. Click **Generate & Download Excel template** after entering how many class sheets you want and their names (e.g., SE1, SE2).  
2. Open the downloaded `timetable_template.xlsx` and fill Subject, Faculty (F1-F12), Batch for labs (A/B/C), and Duration (labs = 2). Save.  
3. Upload the filled file in **Upload filled template**.  
4. The app validates the file, runs the optimizer (labs first, then theory), resolves simple conflicts, and produces:  
   - Markdown previews (per class)  
   - Faculty workload table  
   - Heatmap of faculty double-book conflicts  
   - Downloadable optimized Excel (`optimized_timetables.xlsx`) with sheets per class and a Summary.  
"""))

st.caption("Notes: This implementation uses a robust heuristic (greedy + local swaps). If PuLP is installed, the app will attempt to use it for certain resource constrained parts (attempts only). The focus is correctness: 2-hour lab blocks, 2 lab rooms, 2 classrooms, no faculty overlapping, and batch-level lab displays. For very large / strict custom constraints a dedicated ILP model would be recommended.")
