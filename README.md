<div align="center">

<table>
<tr>
<td align="left" width="65%">

<h1>Student Data Pipeline & UI</h1>

<p>
A careful, auditable workspace for preparing, validating,
selecting, and exporting student data.
</p>

<p>
<strong>DTU · RM Portal Development Selection Competition</strong>
</p>

<p>
<a href="https://student-data-pipeline-aman-dagar-24ec028.streamlit.app/">Live Demo</a>
&nbsp;·&nbsp;
<a href="https://drive.google.com/file/d/1QbIDhrY2BuiOQB5EBMS_jLNQ-25kEKPe/view?usp=sharing">Video Demo</a>
&nbsp;·&nbsp;
<a href="https://github.com/JulmiBhaiPM/student-data-pipeline-ui">Source Code</a>
</p>

</td>

<td align="center" width="35%">

<img src="assets/clawd.gif" alt="Animated project mascot" width="128">

</td>
</tr>
</table>

</div>

---

## About

**Student Data Pipeline & UI** is a Streamlit-based application for preparing raw student records for recruitment-style shortlisting.

The application is designed around a simple workflow:

**Upload → Inspect → Clean → Filter → Manage Status → Shortlist → Export**

It provides a visual workspace where the user can inspect the uploaded dataset, review the processed records, apply a minimum total-score requirement, manage student Active/Debarred status in real time, and export the resulting shortlist.

This project was developed by **Aman Dagar** from **Delhi Technological University (DTU)** as a technical assessment submission for the Student Tech Team / Recruitment Manager (RM) Portal development selection process.

---

## ✨ What it does

### 1. Upload source data

- Upload a student dataset in **CSV/XLSX** format.
- One source dataset is handled at a time.
- Uploading a different source replaces the current dataset.
- The uploaded source is inspected before the processing workflow is applied.

### 2. Clean and validate student records

The processing pipeline is intended to make inconsistent raw student data usable for shortlisting.

It handles the assessment's required data-quality concerns, including:

- Duplicate records
- Inconsistent text / typos
- Missing values
- Inconsistent numeric representations
- Validation of the `Total` column
- Recalculation of `Total` from the subject marks where required

The goal is to turn messy source records into a consistent dataset suitable for filtering and selection.

### 3. Review processed data

The UI provides a table-based view of the processed student records so that the user can inspect the resulting data before applying selection rules.

The workspace also exposes useful dataset information such as:

- Number of rows
- Number of columns
- Source dataset
- Processed student records

### 4. Dynamic minimum-score filtering

A minimum **Total Score** threshold can be changed interactively.

The shortlist updates from the current processed data according to the selected threshold.

The interface also presents basic shortlist statistics, making it easier to understand the effect of the selected cutoff.

### 5. Active / Debarred status management

Each student can be managed through an **Active / Debarred** status control.

- **Active** students remain eligible for the shortlist.
- **Debarred** students are immediately excluded.
- The status change is reflected in the live shortlist without requiring the source dataset to be uploaded again.
- A student can be restored to **Active** when appropriate.

### 6. Export the final shortlist

Once the selection criteria are satisfied, the resulting shortlist can be downloaded as a **CSV** file.

---

## 🧭 Application workflow

1. **Upload one source**
2. **Review raw data**
3. **Run the pipeline**
4. **Review processed data**
5. **Apply selection rules**
6. **Export the shortlist**

The interface keeps the major stages visible so that the user can understand where the data is in the pipeline.

---

## 🎛️ Using the Active / Debarred control

The status control is part of the live selection workflow.

### To debar a student

1. Locate the student in the processed-data/status section.
2. Change their status from **Active** to **Debarred**.
3. The application updates the selection state.
4. The student is no longer considered in the live shortlist, even if their Total Score is above the selected minimum.

### To restore a student

Change the status back from **Debarred** to **Active**.

The student can then become eligible for the shortlist again if they satisfy the current minimum Total Score requirement.

**No dataset re-upload is required for a status change.**

---

## 📊 Dataset schema

| Column | Description |
|---|---|
| `Name` | Student's full name |
| `Gender` | Student gender |
| `Grade` | Academic grade level |
| `Math` | Mathematics marks |
| `Science` | Science marks |
| `English` | English marks |
| `Total` | Total of the three subject marks |

The application validates the relationship between the subject marks and the `Total` field during processing.

---

## 🚀 Running locally

### Requirements

- Python 3
- `pip`
- Git
- Streamlit

### 1. Clone the repository

```bash
git clone https://github.com/JulmiBhaiPM/student-data-pipeline-ui.git
cd student-data-pipeline-ui
```

### 2. Create a virtual environment

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows:

```bash
python -m venv .venv
.venv\\Scripts\\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the application

```bash
streamlit run app.py
```

Streamlit will provide a local URL, normally `http://localhost:8501`.

---

## 🌐 Live deployment

**[Open the live application](https://student-data-pipeline-aman-dagar-24ec028.streamlit.app)**

The live deployment allows the application to be evaluated directly in a browser without requiring local setup.

---

## 🎥 Video demonstration

**[Watch the video demonstration](https://drive.google.com/file/d/1QbIDhrY2BuiOQB5EBMS_jLNQ-25kEKPe/view?usp=sharing)**

The demonstration shows the application workflow, including data upload, inspection, processing, filtering, status handling, and export.

---

## 🗂️ Repository structure

```text
student-data-pipeline-ui/
│
├── app.py
├── requirements.txt
│
├── pipeline/
│   └── ...
│
├── data/
│   └── raw/
│
├── tests/
│   └── ...
│
├── assets/
│   ├── clawd.gif
│   └── generate_clawd.py
│
├── .streamlit/
│   └── config.toml
│
└── .devcontainer/
    └── devcontainer.json
```

### Project mascot

The small orange pixel-art mascot shown at the top of this README is a custom, procedurally generated project asset.

- `assets/clawd.gif` — animated GIF used by the README
- `assets/generate_clawd.py` — Pillow-based generator for the GIF

The mascot is an original pixel-art character rather than a reproduction of third-party branded artwork.

---

## ⚙️ Design principles

- **Clear data flow** — each stage of the workflow is visible.
- **Immediate feedback** — filtering and status changes update the selection state interactively.
- **Data accountability** — cleaning and validation happen before shortlisting.
- **Simple operation** — the user should not need to manually prepare the raw dataset before using the application.
- **Practical output** — the final shortlist can be exported for further use.
- **Readable structure** — application logic, pipeline code, tests, assets, and configuration are separated within the repository.

---

## 🧪 Assessment alignment

The project was built against the DTU Student Tech Team technical assessment requirements.

| Assessment area | Project response |
|---|---|
| Data Cleaning & Pipeline Robustness | Automated processing, duplicate handling, inconsistent data handling, missing-value handling, and Total validation/recalculation |
| UI Functionality & Real-Time Interactivity | Interactive upload, inspection, filtering, status management, and export workflow |
| Time Latency & Performance | Processing and UI updates are performed within the application workflow without requiring manual external processing |
| Code Quality & Architecture | Application, pipeline, tests, configuration, and assets are organized separately |
| Documentation & Video Demonstration | This README documents setup, workflow, functionality, data handling, and usage; video demonstration is linked above |

---

## 👤 Author

**Aman Dagar**  
Delhi Technological University  
B.Tech — Electronics & Communication Engineering

Developed as a technical assessment project for the **DTU Student Tech Team / Recruitment Manager Portal development selection process**.

---

## 📌 Assessment brief

The assessment asks for a Student Data Pipeline & UI capable of uploading and cleaning raw student data, handling duplicates, typos, missing values and the Total column, displaying cleaned records, dynamically filtering by minimum Total Score, managing Active/Debarred status in real time, and exporting the final shortlist. It also requests a GitHub repository, comprehensive README, video demonstration, and preferably a live deployment.

---

<p align="center">
  <strong>Built with Python + Streamlit</strong>
  <br>
  Clean data. Clear decisions. Ready to shortlist.
</p>
