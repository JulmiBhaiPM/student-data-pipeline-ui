# Student Data Pipeline & UI

<p align="center">
  <img src="assets/clawd.gif" width="112" alt="Animated orange project mascot">
</p>

<h1 align="center">Student Data Pipeline & UI</h1>

<p align="center"><strong>Clean data. Clear decisions. Traceable changes.</strong></p>

<p align="center">
  <a href="https://student-data-pipeline-aman-dagar-24ec028.streamlit.app/">🚀 Live Demo</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/JulmiBhaiPM/student-data-pipeline-ui">💻 GitHub</a>
</p>

---

## 👋 Project at a glance

**Student Data Pipeline & UI** is a Streamlit application built for the **RM Portal Development / Student Tech Team technical assessment** at **Delhi Technological University (DTU)**.

The application turns a raw student dataset into a structured, reviewable workflow:

```text
Upload → Inspect → Clean + Validate → Review → Apply Selection Rules
       → Live Shortlist → Active / Debarred Review → Results → Export
```

The assessment requires uploading and cleaning student data, handling duplicates/typos/missing values, validating or recalculating `Total`, filtering candidates by minimum total score, managing Active/Debarred status in real time, and exporting the resulting shortlist. This implementation keeps those operations visible rather than hiding the entire process behind a single opaque action.

---

## 🎯 Assessment context

This project was developed for the **Student Tech Team / Recruitment Manager (RM) Portal technical assessment** conducted by the Career Development and Industry Engagement (CDIE) Office at Delhi Technological University.

The judging areas are:

- **Data Cleaning & Pipeline Robustness**
- **UI Functionality & Real-Time Interactivity**
- **Time Latency & Performance**
- **Code Quality & Architecture**
- **Documentation & Video Demonstration**

The requested deliverables include a GitHub repository, a comprehensive `README.md`, a maximum 90-second demonstration, and preferably a live deployment.

---

# ✨ Features

| Area | What it provides |
|---|---|
| 📥 Data upload | CSV/XLSX source upload |
| 🔎 Raw inspection | Row/column statistics and source preview |
| 🧹 Cleaning | Normalisation, duplicate handling, missing-value handling and data-quality processing |
| ✅ Validation | Structural checks and Total validation/recalculation |
| ⚙️ Pipeline | Explicit processing stage before selection |
| 🎯 Dynamic selection | Minimum Total Score-based candidate selection |
| 📊 Live shortlist | Current matching candidates and basic statistics |
| 🟢 Active / 🔴 Debarred | Per-student administrative status management |
| ⚡ Real-time exclusion | Debarred students are removed from normal shortlist consideration without re-uploading |
| 👤 Human review | Automatic selection and human review remain distinct |
| 📋 Result sets | Shortlisted, Not shortlisted, Debarred and All processed |
| 🧾 Update / audit records | Recorded changes can be reviewed for traceability |
| 📤 Exports | Downloadable result and audit outputs |
| ☁️ Deployment | Streamlit Community Cloud |
| 🧡 Project mascot | Original animated pixel-art accent in `assets/` |

---

# 🧭 How to use the application

The interface follows a numbered workflow so an evaluator can move through the system without needing to understand the implementation first.

## 1 · Upload one source

Use the **Upload Source Data (CSV/XLSX)** control to provide the student dataset.

Supported formats:

- `.csv`
- `.xlsx`

One source dataset is active at a time. Uploading another source replaces the current working dataset.

### Assessment schema

| Column | Meaning |
|---|---|
| `Name` | Student name |
| `Gender` | Student gender |
| `Grade` | Academic grade |
| `Math` | Mathematics marks |
| `Science` | Science marks |
| `English` | English marks |
| `Total` | Total marks |

The supplied assessment sample contains **3,000 records and 7 columns**. The application processes the dataset dynamically rather than conceptually depending on exactly 3,000 rows.

---

## 2 · Inspect raw data

Before processing, the application exposes the uploaded source for inspection.

The interface shows information such as:

- row count;
- column count;
- source filename;
- raw table preview.

The principle is simple:

> **Inspect first. Transform second.**

This distinguishes the source that entered the workflow from the data produced by processing.

---

# 🧹 3 · Run the pipeline

The pipeline prepares the uploaded data for selection.

The cleaning/validation stage handles the kinds of data-quality problems specified by the assessment, including:

- duplicate records;
- inconsistent values / typos;
- missing values;
- inconsistent representations;
- numeric/marks values requiring normalisation;
- structural validation;
- validation or recalculation of the derived `Total` value.

The result is a **processed dataset** that can be reviewed before selection.

```text
RAW DATA
   ↓
CLEAN + VALIDATE
   ↓
PROCESSED DATA
   ↓
SELECTION
```

---

# 🔎 4 · Review processed data

After the pipeline finishes, inspect the processed dataset before making selection decisions.

This separation is intentional:

**raw data → processing → processed data → selection**

---

# 🎯 5 · Apply selection rules

The selection stage works on the processed dataset.

The central control is the **minimum Total Score** requirement. Changing the threshold changes the candidate set considered by the live shortlist.

```text
Processed student records
          ↓
 Minimum Total Score
          ↓
   Eligibility check
          ↓
 Active / Debarred status
          ↓
     Live shortlist
```

---

# 🟢 Active / 🔴 Debarred status

A student's **administrative status is separate from their academic data**.

- 🟢 **Active** — eligible for normal selection consideration.
- 🔴 **Debarred** — excluded from normal shortlist consideration.

## Changing a student's status

1. Locate the student.
2. Change the status between **Active** and **Debarred**.
3. Save/apply the change where the interface requests it.
4. The current selection/result state is recomputed.
5. The change is represented in the update/audit history.

### Active → Debarred

```text
Active → Debarred
```

The student is immediately excluded from normal shortlist consideration. **The dataset does not need to be uploaded again.**

### Debarred → Active

```text
Debarred → Active
```

The student's normal eligibility is recomputed using the current processed data and selection criteria.

Changing administrative status does not rewrite marks, grade, subject values, or calculated academic fields.

```text
Academic data ≠ Administrative status ≠ Human review
```

---

# ⚡ Real-time interaction

The assessment specifically requires a debarred student to stop being considered by the live shortlist without re-uploading the dataset.

```text
Student is Active
       ↓
Change status
       ↓
Student becomes Debarred
       ↓
Selection state updates
       ↓
Student is excluded from normal shortlist consideration
```

Reversing the state allows normal eligibility calculation to run again.

---

# 📊 Result sets

### 🟢 Shortlisted
Students satisfying the current automatic selection conditions and eligible for normal shortlist consideration.

### ⚪ Not shortlisted
Students not selected by the current automatic rule evaluation.

### 🔴 Debarred
Students whose administrative status is Debarred and who are therefore excluded from normal selection consideration.

### 📋 All processed
The complete processed/evaluated dataset with relevant selection and status information.

---

# 👤 Automatic selection vs human review

The application distinguishes between:

**Automatic selection** — what the configured selection rules produce.

**Human review** — what an operator decides after inspecting the result.

**Final state** — the resulting state after the workflow and review actions.

```text
Automatic rule result
        ↓
   Human review
        ↓
   Final result
```

This makes administrative decisions easier to inspect and explain later.

---

# 🧾 Update / audit records

Important state changes are represented through the application's recorded update/audit history rather than silently replacing the previous state.

Where applicable, records can capture information such as:

- timestamp;
- affected student/record;
- affected field;
- previous value;
- new value;
- action/context;
- automated vs human action.

A useful demonstration is:

```text
Select eligible student
        ↓
Active → Debarred
        ↓
Apply / save
        ↓
Shortlist updates
        ↓
Update / audit record is created
```

The state can then be reversed:

```text
Debarred → Active
        ↓
Apply / save
        ↓
Normal eligibility is recomputed
```

An audit-oriented export is also available for reviewing recorded actions.

---

# 📤 Exporting results

Use the application's download controls to export the current result.

Result categories include:

- Shortlisted;
- Not shortlisted;
- Debarred;
- All processed.

An audit/update history export is also available for review.

Exports are generated from the current working state and do not overwrite the original uploaded source.

---

# 🔄 Working with a new dataset

The current upload represents the active working dataset. Uploading another source replaces the current dataset rather than mixing unrelated sources together.

This keeps processing, selection, status and review state associated with the current working context.

---

# 🏗️ Architecture

```text
student-data-pipeline-ui/
│
├── .devcontainer/
│   └── devcontainer.json
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   ├── clawd.gif
│   └── generate_clawd.py
│
├── data/
│   └── raw/
│
├── pipeline/
│   ├── cleaner.py
│   ├── exporter.py
│   ├── pipeline.py
│   ├── results.py
│   ├── rules.py
│   └── selector.py
│
├── tests/
│   ├── test_cleaner.py
│   └── test_integrated_selection.py
│
├── app.py
├── requirements.txt
└── README.md
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| `app.py` | Streamlit UI and application workflow |
| `pipeline/cleaner.py` | Cleaning and normalisation |
| `pipeline/pipeline.py` | Processing orchestration |
| `pipeline/rules.py` | Selection-rule configuration |
| `pipeline/selector.py` | Selection evaluation |
| `pipeline/results.py` | Result, status and review state |
| `pipeline/exporter.py` | Result/audit exports |
| `tests/` | Automated regression and integration coverage |
| `.streamlit/config.toml` | Streamlit configuration |
| `assets/` | Project visual assets |

---

# 🧪 Testing

The repository contains automated tests covering the major processing and selection behaviours, including cleaning, validation, selection rules, result construction, exports, status transitions, human review, audit export and integrated selection behaviour.

Run the tests locally with:

```bash
pytest
```

For a quick syntax/import sanity check:

```bash
python -m compileall app.py pipeline tests
```

---

# 💻 Local setup

## 1. Clone

```bash
git clone https://github.com/JulmiBhaiPM/student-data-pipeline-ui.git
cd student-data-pipeline-ui
```

## 2. Create a virtual environment

```bash
python -m venv .venv
```

### macOS / Linux

```bash
source .venv/bin/activate
```

### Windows

```powershell
.venv\Scripts\activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Run the application

```bash
streamlit run app.py
```

---

# ☁️ Live deployment

The application is deployed using **Streamlit Community Cloud**.

### 🚀 Live application

**https://student-data-pipeline-aman-dagar-24ec028.streamlit.app/**

Deployment configuration:

- branch: `main`
- entry point: `app.py`
- dependencies: `requirements.txt`
- no application database required
- no external API credentials required for normal operation

> The public deployment is intended for assessment/demo use. Do not upload private or confidential student records.

---

# 🎥 90-second demonstration

A final demonstration video will be linked here before submission.

**Video:** `LINK TO BE ADDED`

The intended demonstration flow is:

```text
Upload dataset
    ↓
Inspect raw records
    ↓
Run / review cleaning
    ↓
Set minimum Total Score
    ↓
Review live shortlist
    ↓
Change Active → Debarred
    ↓
Show shortlist updating
    ↓
Show update/audit record
    ↓
Export final result
```

The assessment specifies a **maximum 90-second video** showing the application in action, including upload, cleaned-table review, minimum-score filtering and CSV download.

---

# 🧡 A small project detail

The animated orange pixel-art mascot at the top of this README is an **original project asset** generated procedurally with Pillow.

Source:

```text
assets/generate_clawd.py
```

Generated animation:

```text
assets/clawd.gif
```

It is intentionally a small visual accent for this project rather than a reproduction of another company's branded artwork.

---

# 📌 Assessment requirements covered

| Assessment requirement | Implementation |
|---|---|
| Upload raw student data | CSV/XLSX upload |
| Automatically clean data | Cleaning pipeline |
| Handle duplicates | Cleaning stage |
| Handle typos/inconsistent values | Normalisation/cleaning stage |
| Handle missing values | Cleaning/validation stage |
| Validate/recalculate `Total` | Pipeline validation |
| Display cleaned data | Processed-data review |
| Minimum Total Score filter | Dynamic selection control |
| Live shortlist | Result/selection state |
| Basic statistics | Result summary |
| Export shortlist | Download controls |
| Active/Debarred status | Interactive status management |
| Real-time exclusion | Debarred students excluded without re-upload |
| GitHub repository | Public source repository |
| Comprehensive documentation | This README |
| Video demonstration | Final link added before submission |
| Live deployment | Streamlit Community Cloud |

---

# 🌐 Links

- **Live App:** https://student-data-pipeline-aman-dagar-24ec028.streamlit.app/
- **GitHub Repository:** https://github.com/JulmiBhaiPM/student-data-pipeline-ui
- **90-second Demo:** `LINK TO BE ADDED`

---

# 👨‍💻 Author

## Aman Dagar

**Roll No.: 24/EC/028**  
**Delhi Technological University**  
**B.Tech — Electronics & Communication Engineering**

- GitHub: [@JulmiBhaiPM](https://github.com/JulmiBhaiPM)
- Repository: [student-data-pipeline-ui](https://github.com/JulmiBhaiPM/student-data-pipeline-ui)
- Live Demo: [Student Data Pipeline](https://student-data-pipeline-aman-dagar-24ec028.streamlit.app/)

---

<p align="center">

### 🧡 Built for the RM Portal Development Selection Assessment

**Delhi Technological University · 2026**

Python · Pandas · Streamlit · Git · GitHub

<br>

<em>Clean data. Clear decisions. Traceable changes.</em>

</p>
