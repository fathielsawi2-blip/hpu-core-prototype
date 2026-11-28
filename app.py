
import streamlit as st
import sqlite3
import json
import re
from datetime import datetime
from pathlib import Path

# =========================================================
# HPU CORE 0.1
# Independent Human Processing Architecture
# =========================================================

st.set_page_config(
    page_title="HPU Core",
    page_icon="🧠",
    layout="wide"
)

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "hpu_core.db"

# ---------------- DATABASE ----------------

def db():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def initialize_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                title TEXT,
                domain TEXT,
                input_data TEXT,
                analysis TEXT,
                recommendation TEXT,
                confidence TEXT,
                status TEXT DEFAULT 'Processed'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                decision_id INTEGER,
                actual_outcome TEXT,
                feedback TEXT,
                created_at TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS methodology_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT,
                change_description TEXT,
                created_at TEXT
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM methodology_versions"
        ).fetchone()[0]

        if count == 0:
            conn.execute("""
                INSERT INTO methodology_versions
                (version, change_description, created_at)
                VALUES (?, ?, ?)
            """, (
                "0.1",
                "Initial HPU Core rule framework",
                datetime.now().isoformat(timespec="seconds")
            ))

initialize_db()

# ---------------- PROCESSING RULES ----------------

RISK_WORDS = [
    "risk", "uncertain", "uncertainty", "failure",
    "limited", "shortage", "loss", "delay",
    "danger", "constraint", "problem", "weakness"
]

OPPORTUNITY_WORDS = [
    "opportunity", "growth", "potential", "benefit",
    "demand", "expansion", "profit", "improvement",
    "innovation", "market", "success"
]

URGENCY_WORDS = [
    "urgent", "immediately", "immediate",
    "deadline", "now", "rapid", "quickly"
]

EVIDENCE_WORDS = [
    "data", "research", "evidence", "measured",
    "survey", "results", "report", "verified",
    "statistics", "historical"
]

RESOURCE_WORDS = [
    "limited resources", "budget", "staff",
    "capacity", "resources", "time shortage",
    "insufficient", "cost"
]

def count_matches(text, words):
    text = text.lower()
    return sum(
        1 for word in words
        if re.search(r"\b" + re.escape(word) + r"\b", text)
    )

def analyse_perspective(name, content, words):
    if not content.strip():
        return {
            "name": name,
            "text": "No information supplied.",
            "signals": 0,
            "status": "Missing input"
        }

    signals = count_matches(content, words)

    return {
        "name": name,
        "text": content,
        "signals": signals,
        "status": "Information received"
    }

def detect_conflicts(id_text, ego_text, superego_text):
    conflicts = []

    if (
        count_matches(id_text, OPPORTUNITY_WORDS) > 0
        and count_matches(ego_text, RISK_WORDS) > 0
    ):
        conflicts.append(
            "Opportunity and ambition may conflict with practical constraints."
        )

    if (
        count_matches(id_text, URGENCY_WORDS) > 0
        and count_matches(superego_text, RISK_WORDS) > 0
    ):
        conflicts.append(
            "Pressure for speed may conflict with responsibility and risk control."
        )

    if (
        count_matches(ego_text, RESOURCE_WORDS) > 0
        and count_matches(id_text, OPPORTUNITY_WORDS) > 0
    ):
        conflicts.append(
            "Available resources may not support the desired opportunity."
        )

    if not conflicts:
        conflicts.append(
            "No direct conflict detected by the current rule set. "
            "This does not establish that no conflict exists."
        )

    return conflicts

def generate_criteria(domain):
    common = [
        "Objective clarity",
        "Evidence quality",
        "Resource feasibility",
        "Risk exposure",
        "Expected outcome"
    ]

    domain_specific = {
        "Business": [
            "Market demand",
            "Financial viability"
        ],
        "Personal": [
            "Personal impact",
            "Available time"
        ],
        "Organisational": [
            "Operational readiness",
            "Stakeholder impact"
        ],
        "Strategic": [
            "Strategic alignment",
            "Long-term sustainability"
        ],
        "Other": [
            "Practical suitability",
            "Impact on objectives"
        ]
    }

    return common + domain_specific.get(domain, domain_specific["Other"])

def process_hpu(data):
    combined = " ".join([
        data["situation"],
        data["objective"],
        data["id"],
        data["ego"],
        data["superego"],
        data["evidence"],
        data["constraints"]
    ])

    # Separate perspective analysis
    perspectives = {
        "ID": analyse_perspective(
            "ID",
            data["id"],
            OPPORTUNITY_WORDS + URGENCY_WORDS
        ),
        "EGO": analyse_perspective(
            "EGO",
            data["ego"],
            RESOURCE_WORDS + RISK_WORDS
        ),
        "SUPER-EGO": analyse_perspective(
            "SUPER-EGO",
            data["superego"],
            RISK_WORDS + EVIDENCE_WORDS
        )
    }

    # Information signals
    opportunity_count = count_matches(
        combined, OPPORTUNITY_WORDS
    )
    risk_count = count_matches(
        combined, RISK_WORDS
    )
    evidence_count = count_matches(
        combined, EVIDENCE_WORDS
    )
    urgency_count = count_matches(
        combined, URGENCY_WORDS
    )
    resource_count = count_matches(
        combined, RESOURCE_WORDS
    )

    # Conflict detection
    conflicts = detect_conflicts(
        data["id"],
        data["ego"],
        data["superego"]
    )

    # Evidence gaps
    gaps = []

    if not data["evidence"].strip():
        gaps.append("No supporting evidence was supplied.")

    if not data["objective"].strip():
        gaps.append("The intended objective is missing.")

    if not data["constraints"].strip():
        gaps.append("Constraints have not been specified.")

    if evidence_count == 0:
        gaps.append(
            "The supplied information contains no recognised evidence signals."
        )

    # Context-sensitive criteria
    criteria = generate_criteria(data["domain"])

    # Initial transparent recommendation rules
    if risk_count >= 2 and resource_count > 0:
        recommendation = (
            "Consider a controlled pilot before committing to full implementation."
        )
        decision_type = "Pilot first"

    elif risk_count > opportunity_count and evidence_count == 0:
        recommendation = (
            "Gather additional evidence and reassess before making a commitment."
        )
        decision_type = "Evidence required"

    elif opportunity_count > 0 and risk_count == 0:
        recommendation = (
            "The opportunity deserves further evaluation. "
            "Validate feasibility before committing."
        )
        decision_type = "Further evaluation"

    else:
        recommendation = (
            "A conditional decision is appropriate. "
            "Compare the expected benefits against measurable risks and constraints."
        )
        decision_type = "Conditional evaluation"

    # Confidence is about input completeness, not truth.
    completeness = 0

    for field in [
        "situation", "objective", "id", "ego",
        "superego", "evidence", "constraints"
    ]:
        if data[field].strip():
            completeness += 1

    if completeness >= 6 and evidence_count > 0:
        confidence = "Moderate input completeness"
    elif completeness >= 4:
        confidence = "Limited input completeness"
    else:
        confidence = "Low input completeness"

    return {
        "perspectives": perspectives,
        "signals": {
            "opportunities": opportunity_count,
            "risks": risk_count,
            "evidence": evidence_count,
            "urgency": urgency_count,
            "resource_constraints": resource_count
        },
        "conflicts": conflicts,
        "gaps": gaps,
        "criteria": criteria,
        "decision_type": decision_type,
        "recommendation": recommendation,
        "confidence": confidence,
        "processing_note": (
            "Results are generated by HPU's local rule engine. "
            "They are not AI-generated and are not proof of correctness."
        )
    }

# ---------------- SAVE RESULTS ----------------

def save_decision(data, result):
    with db() as conn:
        conn.execute("""
            INSERT INTO decisions (
                created_at, title, domain, input_data,
                analysis, recommendation, confidence
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(timespec="seconds"),
            data["title"],
            data["domain"],
            json.dumps(data),
            json.dumps(result),
            result["recommendation"],
            result["confidence"]
        ))

# ---------------- INTERFACE ----------------

st.sidebar.title("🧠 HPU Core")
st.sidebar.caption("Human Processing Architecture")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Processing Workspace",
        "Decision History",
        "Feedback & Calibration",
        "System Architecture"
    ]
)

st.sidebar.divider()
st.sidebar.caption("HPU Core 0.1 | Local Processing")
st.sidebar.caption("AI integration: Optional")

# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.title("HPU Core Dashboard")
    st.write(
        "Independent information processing, measurement "
        "and decision architecture."
    )

    with db() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM decisions"
        ).fetchone()[0]

        feedback_count = conn.execute(
            "SELECT COUNT(*) FROM feedback"
        ).fetchone()[0]

        version = conn.execute(
            "SELECT version FROM methodology_versions "
            "ORDER BY id DESC LIMIT 1"
        ).fetchone()[0]

    c1, c2, c3 = st.columns(3)

    c1.metric("Processed decisions", total)
    c2.metric("Feedback records", feedback_count)
    c3.metric("Methodology version", version)

    st.subheader("Core components")

    components = [
        ("Information Intake", "Collects context and information."),
        ("ID Processing", "Identifies ambition and opportunity signals."),
        ("EGO Processing", "Identifies practical constraints and risks."),
        ("SUPER-EGO Processing", "Examines standards and responsibility."),
        ("Measurement Engine", "Identifies signals, conflicts and gaps."),
        ("Decision Engine", "Produces a rule-based recommendation."),
        ("Calibration", "Records feedback for later review.")
    ]

    for name, description in components:
        with st.container(border=True):
            st.write("**" + name + "**")
            st.caption(description)

    st.info(
        "This is an early prototype. Component descriptions "
        "do not imply that every advanced capability is implemented."
    )

# ---------------- PROCESSING WORKSPACE ----------------

elif page == "Processing Workspace":

    st.title("HPU Processing Workspace")

    st.write(
        "Enter a situation and its different perspectives. "
        "HPU Core will process them independently."
    )

    with st.form("hpu_input"):

        title = st.text_input(
            "Processing title",
            "New HPU experiment"
        )

        domain = st.selectbox(
            "Decision domain",
            [
                "Business",
                "Personal",
                "Organisational",
                "Strategic",
                "Other"
            ]
        )

        situation = st.text_area(
            "Situation",
            placeholder="Describe the situation..."
        )

        objective = st.text_area(
            "Desired objective",
            placeholder="What outcome is intended?"
        )

        st.subheader("Cognitive perspectives")

        id_text = st.text_area(
            "ID — Drives, desires and opportunities",
            placeholder="What is wanted? What opportunities exist?"
        )

        ego_text = st.text_area(
            "EGO — Reality, resources and feasibility",
            placeholder="What is practical? What constraints exist?"
        )

        superego_text = st.text_area(
            "SUPER-EGO — Principles and responsibility",
            placeholder="What standards, values and responsibilities apply?"
        )

        st.subheader("Supporting information")

        evidence = st.text_area(
            "Evidence and available data",
            placeholder="Supply verified facts, research or measurements..."
        )

        constraints = st.text_area(
            "Constraints and limitations",
            placeholder="Budget, time, capacity, rules and limitations..."
        )

        submitted = st.form_submit_button(
            "Process with HPU Core",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if not situation.strip():
            st.error("Please enter a situation first.")

        else:

            data = {
                "title": title,
                "domain": domain,
                "situation": situation,
                "objective": objective,
                "id": id_text,
                "ego": ego_text,
                "superego": superego_text,
                "evidence": evidence,
                "constraints": constraints
            }

            result = process_hpu(data)
            save_decision(data, result)

            st.session_state["last_result"] = result
            st.session_state["last_input"] = data

            st.success("HPU processing completed.")

    if "last_result" in st.session_state:

        result = st.session_state["last_result"]

        st.divider()
        st.header("Processing Results")

        st.subheader("1. Perspective analysis")

        for name, perspective in result["perspectives"].items():
            with st.expander(name + " — " + perspective["status"]):
                st.write(perspective["text"])
                st.write(
                    "Recognised signals:",
                    perspective["signals"]
                )

        st.subheader("2. Measurement signals")

        cols = st.columns(5)

        for col, (name, value) in zip(
            cols, result["signals"].items()
        ):
            col.metric(name.replace("_", " ").title(), value)

        st.subheader("3. Identified conflicts")

        for conflict in result["conflicts"]:
            st.warning(conflict)

        st.subheader("4. Evidence gaps")

        if result["gaps"]:
            for gap in result["gaps"]:
                st.info(gap)
        else:
            st.success("No missing mandatory input fields detected.")

        st.subheader("5. Context-sensitive criteria")

        for criterion in result["criteria"]:
            st.write("- " + criterion)

        st.subheader("6. HPU decision")

        st.write("**Decision type:**", result["decision_type"])

        st.success(result["recommendation"])

        st.write("**Input completeness:**", result["confidence"])

        st.caption(result["processing_note"])

# ---------------- DECISION HISTORY ----------------

elif page == "Decision History":

    st.title("Decision History")

    with db() as conn:
        rows = conn.execute("""
            SELECT id, created_at, title, domain,
                   recommendation, confidence
            FROM decisions
            ORDER BY id DESC
        """).fetchall()

    if not rows:
        st.info("No decisions have been processed yet.")

    else:
        for row in rows:

            with st.expander(
                f"#{row[0]} — {row[2]} | {row[1]}"
            ):

                st.write("**Domain:**", row[3])
                st.write("**Recommendation:**", row[4])
                st.write("**Input completeness:**", row[5])

                with db() as conn:
                    record = conn.execute(
                        "SELECT input_data, analysis "
                        "FROM decisions WHERE id = ?",
                        (row[0],)
                    ).fetchone()

                if record:
                    st.json(json.loads(record[0]))
                    st.json(json.loads(record[1]))

# ---------------- FEEDBACK ----------------

elif page == "Feedback & Calibration":

    st.title("Feedback & Calibration")

    st.write(
        "Record what happened after a decision. "
        "Feedback is stored for review; it does not automatically "
        "rewrite HPU processing rules."
    )

    with db() as conn:
        decisions = conn.execute("""
            SELECT id, title FROM decisions
            ORDER BY id DESC
        """).fetchall()

    if not decisions:
        st.info("Process a decision before recording feedback.")

    else:

        labels = {
            f"#{item[0]} — {item[1]}": item[0]
            for item in decisions
        }

        selected = st.selectbox(
            "Select a previous decision",
            list(labels.keys())
        )

        outcome = st.selectbox(
            "Actual outcome",
            [
                "Successful",
                "Partially successful",
                "Unsuccessful",
                "Still in progress",
                "Unknown"
            ]
        )

        feedback_text = st.text_area(
            "Feedback and observations"
        )

        if st.button("Save feedback", type="primary"):

            with db() as conn:
                conn.execute("""
                    INSERT INTO feedback (
                        decision_id, actual_outcome,
                        feedback, created_at
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    labels[selected],
                    outcome,
                    feedback_text,
                    datetime.now().isoformat(timespec="seconds")
                ))

            st.success("Feedback recorded.")

    st.divider()
    st.subheader("Methodology history")

    with db() as conn:
        versions = conn.execute("""
            SELECT version, change_description, created_at
            FROM methodology_versions
            ORDER BY id DESC
        """).fetchall()

    for version in versions:
        st.write(
            f"**Version {version[0]}** — {version[1]}"
        )
        st.caption(version[2])

# ---------------- ARCHITECTURE ----------------

elif page == "System Architecture":

    st.title("HPU System Architecture")

    st.markdown("""
    ### 1. Information Intake
    Receives information from people, databases,
    documents and connected tools.

    ### 2. Cognitive Processing
    Separates information into ID, EGO and SUPER-EGO
    perspectives.

    ### 3. HPU Measurement
    Identifies evidence, conflicts, risks, opportunities
    and context-sensitive evaluation criteria.

    ### 4. HPU Decision Engine
    Applies transparent processing rules and generates
    structured recommendations.

    ### 5. Experience and Calibration
    Stores decisions and actual outcomes for review.

    ### 6. Optional AI Integration
    External AI providers can be connected through
    replaceable adapters. They are not required by
    the current local processing engine.
    """)

    st.info(
        "Current prototype limitation: signal recognition "
        "uses transparent keyword rules. Advanced semantic "
        "processing, adaptive measurement, provider adapters "
        "and validated decision models remain development tasks."
    )

    st.subheader("Database status")

    st.write("Database:", str(DB_PATH))
    st.write("Exists:", DB_PATH.exists())

st.sidebar.divider()
st.sidebar.caption("Human Processing Unit")
st.sidebar.caption("Independent Core | Prototype 0.1")
