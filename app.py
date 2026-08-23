from __future__ import annotations

import hashlib
import io
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from pipeline.exporter import export_audit_records, export_result_sets
from pipeline.pipeline import run_pipeline
from pipeline.results import (
    AUTOMATIC_SELECTION,
    FINAL_SELECTION,
    HUMAN_REVIEW,
    build_result_sets,
    evaluate_selection,
    update_human_review,
    update_student_status,
)
from pipeline.rules import SelectionRules


st.set_page_config(
    page_title="Student Data Pipeline",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)


CUSTOM_CSS = """
<style>
    .stApp {
        background: var(--background-color);
    }

    [data-testid="stHeader"] {
        background: color-mix(in srgb, var(--background-color) 94%, transparent);
        border-bottom: 1px solid var(--border-color);
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid var(--border-color);
    }

    .block-container {
        max-width: 1440px;
        padding-top: 3rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3 {
        letter-spacing: -0.025em;
    }

    h1 {
        font-weight: 600;
    }

    .app-kicker {
        color: var(--orange-color);
        font-size: 0.78rem;
        font-weight: 650;
        letter-spacing: 0.09em;
        margin-bottom: 0.55rem;
        text-transform: uppercase;
    }

    .app-intro {
        color: var(--text-color);
        font-size: 1.08rem;
        line-height: 1.6;
        margin-bottom: 1.8rem;
        max-width: 45rem;
        opacity: 0.78;
    }

    .quiet-panel {
        background: var(--secondary-background-color);
        border: 1px solid var(--border-color);
        border-radius: 0.65rem;
        margin: 0.25rem 0 1.5rem;
        padding: 1.15rem 1.25rem;
    }

    .quiet-panel p {
        color: var(--text-color);
        line-height: 1.55;
        margin: 0;
        opacity: 0.78;
    }

    .step-label {
        color: var(--text-color);
        font-size: 0.72rem;
        font-weight: 650;
        letter-spacing: 0.08em;
        margin-bottom: 0.2rem;
        opacity: 0.58;
        text-transform: uppercase;
    }

    div[data-testid="stMetric"] {
        background: transparent;
        border-left: 2px solid var(--orange-color);
        padding-left: 0.8rem;
    }

    div[data-testid="stMetricLabel"] {
        font-size: 0.78rem;
        letter-spacing: 0.015em;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid var(--border-color);
        border-radius: 0.55rem;
        overflow: hidden;
    }

    div[data-testid="stTabs"] button {
        font-size: 0.9rem;
        padding-left: 0.75rem;
        padding-right: 0.75rem;
    }

    div[data-testid="stFileUploader"] {
        background: var(--secondary-background-color);
        border: 1px dashed var(--border-color);
        border-radius: 0.65rem;
        padding: 0.4rem;
    }

    .stButton > button, .stDownloadButton > button {
        border-radius: 0.45rem;
        font-weight: 560;
    }

    [data-testid="stStatusWidget"] {
        border-radius: 0.55rem;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


RESULT_SET_ORDER = (
    ("shortlisted", "Shortlisted"),
    ("not_shortlisted", "Not shortlisted"),
    ("debarred", "Debarred"),
    ("all_processed", "All processed"),
)


def _initialise_state() -> None:
    defaults: dict[str, Any] = {
        "upload_signature": None,
        "raw_data": None,
        "file_name": None,
        "upload_error": None,
        "pipeline_result": None,
        "pipeline_error": None,
        "processed_data": None,
        "audit_records": [],
        "uploader_nonce": 0,
        "same_file_message": None,
        "duplicate_notice_signature": None,
        "is_applying_rules": False,
        "rules_values": {
            "minimum_total_score": SelectionRules().minimum_total_score,
            "active_status": SelectionRules().active_status,
            "debarred_status": SelectionRules().debarred_status,
        },
        "rule_results": None,
        "exported_files": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _clear_processing_state() -> None:
    st.session_state.pipeline_result = None
    st.session_state.pipeline_error = None
    st.session_state.rule_results = None
    st.session_state.exported_files = None
    st.session_state.processed_data = None
    st.session_state.audit_records = []
    st.session_state.is_applying_rules = False


def _reset_dataset() -> None:
    """Clear only the current source and every state derived from it."""
    _clear_processing_state()
    st.session_state.upload_signature = None
    st.session_state.raw_data = None
    st.session_state.file_name = None
    st.session_state.upload_error = None
    st.session_state.same_file_message = None
    st.session_state.duplicate_notice_signature = None
    st.session_state.uploader_nonce += 1


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _student_label(dataframe: pd.DataFrame, index: Any) -> str:
    if "Name" in dataframe.columns and not pd.isna(dataframe.at[index, "Name"]):
        return str(dataframe.at[index, "Name"])
    return f"Row {index}"


def _processing_audit_records(result: dict[str, Any]) -> list[dict[str, Any]]:
    dataframe = result["cleaned_data"]
    records: list[dict[str, Any]] = []
    for change in result["audit"]["changes"]:
        row = change.get("row")
        records.append(
            {
                "timestamp": _now(),
                "record_type": "automatic_processing",
                "student": _student_label(dataframe, row) if row in dataframe.index else "Dataset",
                **change,
            }
        )
    for item in result["audit"]["review_items"]:
        records.append(
            {
                "timestamp": _now(),
                "record_type": "review_condition",
                "student": "Dataset",
                "reason": item.get("reason"),
                "review_type": item.get("type"),
                "details": str(item),
            }
        )
    return records


def _record_human_action(record: dict[str, Any], dataframe: pd.DataFrame) -> None:
    row = record.get("row")
    st.session_state.audit_records.append(
        {
            "timestamp": _now(),
            "student": _student_label(dataframe, row) if row in dataframe.index else "Dataset",
            "automatic_selection": dataframe.at[row, AUTOMATIC_SELECTION] if row in dataframe.index else pd.NA,
            "human_review": dataframe.at[row, HUMAN_REVIEW] if row in dataframe.index else pd.NA,
            "final_selection": dataframe.at[row, FINAL_SELECTION] if row in dataframe.index else pd.NA,
            **record,
        }
    )


def _read_upload(upload_name: str, content: bytes) -> pd.DataFrame:
    suffix = Path(upload_name).suffix.lower()
    buffer = io.BytesIO(content)

    if suffix == ".csv":
        return pd.read_csv(buffer)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(buffer)

    raise ValueError("Please upload a CSV or Excel (.xlsx/.xls) file.")


def _table_config(dataframe: pd.DataFrame) -> dict[str, Any] | None:
    if "Total" in dataframe.columns:
        return {
            "Total": st.column_config.NumberColumn(
                "Total",
                help="Recorded total score",
                format="%.0f",
            )
        }
    return None


def _show_dataframe(dataframe: pd.DataFrame, *, height: int = 420) -> None:
    # Excel sources can contain a mix of strings and numbers in one object
    # column. This copy only makes those cells Arrow-safe for Streamlit's
    # renderer; profiling, validation, and pipeline processing keep the
    # original DataFrame untouched.
    display_dataframe = dataframe.copy()
    for column in display_dataframe.columns:
        series = display_dataframe[column]
        if not pd.api.types.is_object_dtype(series):
            continue

        value_types = {type(value) for value in series.dropna()}
        if len(value_types) > 1:
            display_dataframe[column] = series.astype("string")

    st.dataframe(
        display_dataframe,
        column_config=_table_config(display_dataframe),
        hide_index=True,
        width="stretch",
        height=height,
    )


def _profile_summary(profile: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for column in profile["columns"]:
        numeric = profile["numeric_analysis"][column]
        rows.append(
            {
                "Column": column,
                "Data type": profile["data_types"][column]["pandas_dtype"],
                "Missing": profile["missing_values"][column],
                "Numeric-like": numeric["numeric_like"],
                "Decorated numeric": numeric["decorated_numeric"],
                "Non-numeric": numeric["non_numeric"],
            }
        )
    return pd.DataFrame(rows)


def _show_profile_comparison(
    before: dict[str, Any], after: dict[str, Any]
) -> None:
    before_missing = sum(before["missing_values"].values())
    after_missing = sum(after["missing_values"].values())

    st.markdown("#### Before and after diagnostics")
    metrics = st.columns(4)
    metrics[0].metric("Rows", f"{before['rows']:,}", f"after {after['rows']:,}")
    metrics[1].metric(
        "Columns", f"{len(before['columns']):,}", f"after {len(after['columns']):,}"
    )
    metrics[2].metric("Missing values", f"{before_missing:,}", f"after {after_missing:,}")
    metrics[3].metric(
        "Exact duplicates",
        f"{before['duplicate_analysis']['exact_duplicate_rows']:,}",
        f"after {after['duplicate_analysis']['exact_duplicate_rows']:,}",
    )

    before_table, after_table = st.columns(2)
    with before_table:
        st.caption("Before processing")
        _show_dataframe(_profile_summary(before), height=330)
    with after_table:
        st.caption("After safe processing")
        _show_dataframe(_profile_summary(after), height=330)


def _show_validation(validation: dict[str, Any]) -> None:
    st.markdown("#### Validation gate")
    if validation["valid"]:
        st.success(
            "Validation passed. Rows and columns were preserved, and the input "
            "schema remains structurally processable."
        )
    else:
        st.error(
            "Validation requires human review. Selection and export remain gated "
            "until the input structure is corrected."
        )

    checks = pd.DataFrame(
        [
            {"Check": "Core schema valid", "Passed": validation["structural_checks"]["core_schema_valid"]},
            {"Check": "No duplicate column names", "Passed": not bool(validation["structural_checks"]["duplicate_column_names"])},
            {"Check": "Row count preserved", "Passed": validation["processing_checks"]["row_count_preserved"]},
            {"Check": "Columns preserved", "Passed": validation["processing_checks"]["columns_preserved"]},
            {"Check": "Audit row counts match", "Passed": validation["processing_checks"]["audit_rows_match"]},
            {"Check": "Audit review count matches", "Passed": validation["processing_checks"]["review_count_matches"]},
        ]
    )
    st.dataframe(checks, hide_index=True, width="stretch")


def _current_results(pipeline_result: dict[str, Any]) -> dict[str, pd.DataFrame]:
    return st.session_state.rule_results or pipeline_result["results"]


def _apply_rules(pipeline_result: dict[str, Any], rules: SelectionRules) -> None:
    """Rebuild selection only, from the authoritative processed dataframe."""
    processed = st.session_state.processed_data
    if processed is None:
        processed = pipeline_result["cleaned_data"]
    evaluated = evaluate_selection(processed, rules)
    st.session_state.processed_data = evaluated
    pipeline_result["cleaned_data"] = evaluated
    st.session_state.rule_results = build_result_sets(evaluated)
    st.session_state.exported_files = None


def _show_audit_and_review(result: dict[str, Any]) -> None:
    audit = result["audit"]
    after_profile = result["after_profile"]

    counts = st.columns(3)
    counts[0].metric("Recorded safe changes", f"{audit['change_count']:,}")
    counts[1].metric("Review items", f"{audit['review_count']:,}")
    counts[2].metric(
        "Normalized duplicate candidates",
        f"{after_profile['duplicate_analysis']['normalized_duplicate_candidates']:,}",
    )

    consistency = after_profile["cross_field_consistency"]["total_vs_subject_sum"]
    if isinstance(consistency, dict):
        st.caption(
            "Total-score consistency: "
            f"{consistency['checked']:,} checked, {consistency['mismatches']:,} mismatches."
        )
    else:
        st.caption("Total-score consistency was not checked because required fields are absent.")

    if audit["review_items"]:
        st.markdown("#### Human-review queue")
        _show_dataframe(pd.DataFrame(audit["review_items"]), height=260)
    else:
        st.success("No review-only conditions were reported by the cleaner.")

    processed = st.session_state.processed_data
    if processed is None:
        return

    st.markdown("#### Administrative status")
    st.caption("Status is a clerk-controlled administrative state. It is never a selection result.")
    editable = st.data_editor(
        processed,
        key="status-editor",
        hide_index=False,
        disabled=[column for column in processed.columns if column != "Status"],
        column_config={
            "Status": st.column_config.SelectboxColumn(
                "Administrative status",
                options=["Active", "Debarred"],
                required=True,
            )
        },
        width="stretch",
        height=360,
    )
    if st.button("Save status changes", type="primary"):
        rules = SelectionRules(**st.session_state.rules_values)
        updated = processed
        action_records = []
        change_count = 0
        for index in processed.index:
            selected_status = editable.at[index, "Status"]
            updated, record = update_student_status(updated, index, selected_status, rules)
            if record:
                action_records.append(record)
                change_count += 1
        if change_count:
            st.session_state.processed_data = updated
            _apply_rules(result, rules)
            for record in action_records:
                _record_human_action(record, st.session_state.processed_data)
            st.success(f"Saved {change_count} administrative status change{'s' if change_count != 1 else ''}.")
            st.rerun()
        else:
            st.info("No administrative status changes to save.")

    shortlisted = processed.loc[processed[AUTOMATIC_SELECTION] == "Shortlisted"].copy()
    st.markdown("#### Shortlist review")
    if shortlisted.empty:
        st.info("No automatically shortlisted students are awaiting review.")
    else:
        review_columns = [column for column in shortlisted.columns if column != HUMAN_REVIEW]
        review_editor = st.data_editor(
            shortlisted,
            key="shortlist-review-editor",
            hide_index=False,
            disabled=review_columns,
            column_config={
                HUMAN_REVIEW: st.column_config.SelectboxColumn(
                    "Human review", options=["", "Keep", "Removed"],
                    help="Removing a shortlist preserves the automatic selection in the audit trail.",
                )
            },
            width="stretch",
            height=280,
        )
        if st.button("Save shortlist review"):
            updated = processed
            action_records = []
            change_count = 0
            for index in shortlisted.index:
                decision = review_editor.at[index, HUMAN_REVIEW]
                updated, record = update_human_review(updated, index, "" if pd.isna(decision) else str(decision))
                if record:
                    action_records.append(record)
                    change_count += 1
            if change_count:
                st.session_state.processed_data = updated
                _apply_rules(result, SelectionRules(**st.session_state.rules_values))
                for record in action_records:
                    _record_human_action(record, st.session_state.processed_data)
                st.success("Shortlist review saved.")
                st.rerun()
            else:
                st.info("No shortlist review changes to save.")

    st.markdown("#### Recorded audit trail")
    if st.session_state.audit_records:
        _show_dataframe(pd.DataFrame(st.session_state.audit_records), height=360)
    else:
        st.info("No automatic or human audit records are available.")


def _show_results(results: dict[str, pd.DataFrame]) -> None:
    result_tabs = st.tabs([label for _, label in RESULT_SET_ORDER])
    for tab, (key, label) in zip(result_tabs, RESULT_SET_ORDER, strict=True):
        dataframe = results[key]
        with tab:
            st.caption(f"{len(dataframe):,} student record{'s' if len(dataframe) != 1 else ''}")
            _show_dataframe(dataframe, height=520)


def _show_export(results: dict[str, pd.DataFrame]) -> None:
    st.markdown("#### CSV export")
    st.write(
        "Generate the four finalized result sets with the pipeline exporter, then "
        "download the individual CSV files."
    )

    if st.button("Generate exports", type="primary", width="content"):
        try:
            output_dir = Path(tempfile.mkdtemp(prefix="student-data-pipeline-"))
            st.session_state.exported_files = export_result_sets(results, output_dir)
            st.session_state.exported_files["audit_review"] = export_audit_records(
                st.session_state.audit_records, output_dir
            )
            st.success("Exports are ready to download.")
        except Exception as error:
            st.session_state.exported_files = None
            st.error(f"The exporter could not create CSV files: {error}")

    exported = st.session_state.exported_files
    if exported:
        download_columns = st.columns(2)
        for index, (key, label) in enumerate(RESULT_SET_ORDER):
            path = exported[key]
            with download_columns[index % 2]:
                st.download_button(
                    f"Download {label}",
                    data=path.read_bytes(),
                    file_name=path.name,
                    mime="text/csv",
                    key=f"download-{key}",
                    width="stretch",
                )
        st.download_button(
            "Download Audit & Review",
            data=exported["audit_review"].read_bytes(),
            file_name=exported["audit_review"].name,
            mime="text/csv",
            key="download-audit-review",
            width="stretch",
        )


def main() -> None:
    _initialise_state()

    with st.sidebar:
        st.markdown("### Student data pipeline")
        st.caption("A careful workspace for preparing, reviewing, selecting, and exporting student records.")
        st.divider()
        st.markdown("#### Workflow")
        st.markdown("1. Upload one source\n2. Review raw data\n3. Run pipeline\n4. Review processed data\n5. Apply rules\n6. Export")
        if st.session_state.raw_data is not None:
            st.divider()
            st.markdown("#### Current source")
            st.caption(st.session_state.file_name or "Uploaded dataset")
            st.caption(
                f"{len(st.session_state.raw_data):,} rows · "
                f"{len(st.session_state.raw_data.columns):,} columns"
            )
            if st.button("Start new dataset", width="stretch"):
                _reset_dataset()
                st.rerun()

    st.markdown('<div class="app-kicker">Student data operations</div>', unsafe_allow_html=True)
    st.title("Prepare student data with care")
    st.markdown(
        '<div class="app-intro">Upload a source file, inspect it before any changes, '
        'then run the finalized pipeline. The workspace keeps cleaning decisions, validation, '
        'selection, and export visibly accountable.</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="step-label">1 · Upload source data</div>', unsafe_allow_html=True)
    st.caption("CSV/XLSX · one source file at a time. Uploading a different file replaces the current dataset.")
    uploaded_file = st.file_uploader(
        "Upload source data (CSV/XLSX)",
        type=["csv", "xlsx", "xls"],
        help="One source dataset at a time. CSV, XLSX, and XLS are supported.",
        key=f"source-upload-{st.session_state.uploader_nonce}",
    )

    if uploaded_file is not None:
        content = uploaded_file.getvalue()
        signature = hashlib.sha256(content).hexdigest()
        if signature != st.session_state.upload_signature:
            _clear_processing_state()
            st.session_state.upload_signature = signature
            st.session_state.duplicate_notice_signature = None
            st.session_state.file_name = uploaded_file.name
            st.session_state.raw_data = None
            st.session_state.upload_error = None
            try:
                dataframe = _read_upload(uploaded_file.name, content)
                if dataframe.empty:
                    raise ValueError("The uploaded file contains no data rows.")
                st.session_state.raw_data = dataframe
            except Exception as error:
                st.session_state.upload_error = str(error)
        elif st.session_state.duplicate_notice_signature != signature:
            st.session_state.same_file_message = (
                "This exact source file is already loaded. It was not added or merged again."
            )
            st.session_state.duplicate_notice_signature = signature

    if st.session_state.upload_error:
        st.error(f"Unable to read this file: {st.session_state.upload_error}")
        return

    raw_data = st.session_state.raw_data
    if raw_data is None:
        st.markdown(
            '<div class="quiet-panel"><p>Start with a CSV or Excel file. Nothing is '
            'processed automatically: you can inspect the raw data first, then explicitly '
            'run the pipeline when ready.</p></div>',
            unsafe_allow_html=True,
        )
        return

    if st.session_state.same_file_message:
        st.info(st.session_state.same_file_message)
        st.session_state.same_file_message = None

    st.markdown('<div class="step-label">2 · Inspect raw dataset</div>', unsafe_allow_html=True)
    preview_columns = st.columns(3)
    preview_columns[0].metric("Rows", f"{len(raw_data):,}")
    preview_columns[1].metric("Columns", f"{len(raw_data.columns):,}")
    preview_columns[2].metric("Source", st.session_state.file_name or "Uploaded file")
    _show_dataframe(raw_data, height=360)

    st.markdown('<div class="step-label">3 · Process</div>', unsafe_allow_html=True)
    if st.button("Run pipeline", type="primary"):
        st.session_state.pipeline_error = None
        st.session_state.rule_results = None
        st.session_state.exported_files = None
        try:
            with st.status("Processing student data", expanded=True) as status:
                status.write("Profiling the raw dataset and checking its structure.")
                result = run_pipeline(raw_data)
                status.write("Recording safe cleaning actions and validating the result.")
                st.session_state.pipeline_result = result
                st.session_state.processed_data = result["cleaned_data"].copy(deep=True)
                st.session_state.audit_records = _processing_audit_records(result)
                if result["validation"]["valid"]:
                    current_rules = SelectionRules(**st.session_state.rules_values)
                    _apply_rules(result, current_rules)
                status.update(label="Pipeline processing complete", state="complete", expanded=False)
        except Exception as error:
            st.session_state.pipeline_result = None
            st.session_state.pipeline_error = str(error)

    if st.session_state.pipeline_error:
        st.error(f"The pipeline could not process this file: {st.session_state.pipeline_error}")
        return

    result = st.session_state.pipeline_result
    if result is None:
        st.markdown(
            '<div class="quiet-panel"><p>The source is ready for explicit processing. '
            'Running the pipeline will create diagnostics, a cleaning audit, validation, '
            'and the initial result sets.</p></div>',
            unsafe_allow_html=True,
        )
        return

    if result["status"] == "REQUIRES_HUMAN_REVIEW":
        st.warning(
            "This dataset requires human review. Diagnostics and audit details remain available, "
            "but rule selection and export are gated until validation passes."
        )
    else:
        st.success("Pipeline complete. The processed data and initial selection results are ready for review.")

    overview_tab, diagnostics_tab, review_tab, rules_tab, results_tab, export_tab = st.tabs(
        ["Processed data", "Diagnostics", "Audit & review", "Selection rules", "Results", "Export"]
    )

    with overview_tab:
        st.markdown("#### Processed / Cleaned Data")
        st.caption("This is the authoritative downstream dataset used for review, selection, results, and exports.")
        processed_view = st.session_state.processed_data
        _show_dataframe(
            processed_view if processed_view is not None else result["cleaned_data"],
            height=460,
        )
        st.divider()
        _show_validation(result["validation"])
        st.divider()
        _show_profile_comparison(result["before_profile"], result["after_profile"])

    with diagnostics_tab:
        st.markdown("#### Input structure")
        schema = result["after_profile"]["schema"]
        schema_table = pd.DataFrame(
            [
                {"Item": "Required core fields missing", "Value": ", ".join(schema["missing_core_columns"]) or "None"},
                {"Item": "Optional fields missing", "Value": ", ".join(schema["missing_optional_columns"]) or "None"},
                {"Item": "Extra fields", "Value": ", ".join(schema["extra_columns"]) or "None"},
                {"Item": "Duplicate column names", "Value": ", ".join(map(str, schema["duplicate_column_names"])) or "None"},
            ]
        )
        st.dataframe(schema_table, hide_index=True, width="stretch")
        st.markdown("#### Detailed post-processing profile")
        _show_dataframe(_profile_summary(result["after_profile"]), height=440)

    with review_tab:
        _show_audit_and_review(result)

    with rules_tab:
        st.markdown("#### Selection configuration")
        st.caption(
            "These are the exact `SelectionRules` fields. Applying them reuses the processed "
            "dataset and calls the existing selector and result-set builder; it does not rerun "
            "cleaning or profiling."
        )
        if not result["validation"]["valid"]:
            st.warning("Selection is unavailable until the validation gate passes.")
        else:
            current = st.session_state.rules_values
            with st.form("selection-rules-form"):
                first_column, second_column = st.columns([1, 2])
                with first_column:
                    minimum_total_score = st.number_input(
                        "Minimum total score",
                        min_value=0.0,
                        value=float(current["minimum_total_score"]),
                        step=1.0,
                    )
                with second_column:
                    st.caption("Administrative statuses are fixed as Active and Debarred. They are not selection outcomes.")
                apply_selection = st.form_submit_button(
                    "Apply selection rules",
                    type="primary",
                    disabled=st.session_state.is_applying_rules,
                )

            if apply_selection:
                try:
                    st.session_state.is_applying_rules = True
                    rules = SelectionRules(
                        minimum_total_score=minimum_total_score,
                        active_status=current["active_status"],
                        debarred_status=current["debarred_status"],
                    )
                    rules.validate()
                    with st.spinner("Applying rules…"):
                        _apply_rules(result, rules)
                    st.session_state.rules_values = {
                        "minimum_total_score": minimum_total_score,
                        "active_status": current["active_status"],
                        "debarred_status": current["debarred_status"],
                    }
                    st.success("Rules applied ✓ Results updated without rerunning the pipeline.")
                except Exception as error:
                    st.error(f"Selection rules could not be applied: {error}")
                finally:
                    st.session_state.is_applying_rules = False

            active_rules = st.session_state.rules_values
            st.info(
                "Current configuration: total score at least "
                f"{active_rules['minimum_total_score']:g}; active status "
                f"{active_rules['active_status']}; debarred status "
                f"{active_rules['debarred_status']}."
            )

    with results_tab:
        if not result["validation"]["valid"]:
            st.warning("Results are gated because this pipeline run requires human review.")
        else:
            current_results = _current_results(result)
            result_counts = st.columns(4)
            for column, (key, label) in zip(result_counts, RESULT_SET_ORDER, strict=True):
                column.metric(label, f"{len(current_results[key]):,}")
            st.caption(
                "Result membership reflects the currently applied SelectionRules. "
                "The processed data itself is preserved by the backend result-set contract."
            )
            _show_results(current_results)

    with export_tab:
        if not result["validation"]["valid"]:
            st.warning("Exports are unavailable until the validation gate passes.")
        else:
            _show_export(_current_results(result))


if __name__ == "__main__":
    main()
