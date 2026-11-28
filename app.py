import streamlit as st
import sqlite3
import json
import re
from datetime import datetime

DB = "hpu_platform.db"
CV_SOURCE = "Alaa Zahran Executive Detailed CV 2026"

st.set_page_config(page_title="HPU | Multi-Profile", page_icon="🧠", layout="wide")


# ---------------- DATABASE ----------------

def db():
    return sqlite3.connect(DB, check_same_thread=False)


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                profile_type TEXT NOT NULL,
                description TEXT,
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                category TEXT,
                details TEXT,
                source TEXT,
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS work_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                item_type TEXT,
                title TEXT,
                objective TEXT,
                description TEXT,
                id_input TEXT,
                ego_input TEXT,
                superego_input TEXT,
                analysis TEXT,
                retrieved_evidence TEXT,
                recommendation TEXT,
                status TEXT,
                created_at TEXT
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM profiles"
        ).fetchone()[0]

        if count == 0:
            conn.execute("""
                INSERT INTO profiles
                (name, profile_type, description, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                "Dr. Alaa Zahran",
                "Person",
                "Strategic and corporate communications executive. First HPU demonstration profile.",
                datetime.now().isoformat(timespec="seconds")
            ))

        alaa_id = conn.execute(
            "SELECT id FROM profiles WHERE name = ?",
            ("Dr. Alaa Zahran",)
        ).fetchone()[0]

        knowledge_count = conn.execute(
            "SELECT COUNT(*) FROM knowledge WHERE profile_id = ?",
            (alaa_id,)
        ).fetchone()[0]

        if knowledge_count == 0:
            seed = [
                ("Executive Profile",
                 "Strategic and corporate communications executive with 19+ years of experience across Saudi government, Vision 2030 transformation, consulting and events. Specialties include strategic communication, integrated marketing communication, reputation, brand management, programme leadership and executive advisory."),

                ("Current Role",
                 "Operations Director at SUMMIT Events & Exhibitions, November 2025 to present. Leads a 25-person multidisciplinary team and oversees client projects, events, exhibitions, marketing communication, creative production, suppliers, delivery governance and client relationships."),

                ("Nahj Arabia",
                 "General Manager and Partner, June 2024 to November 2025. Managed 60+ professionals across company and client-project teams, consulting, communications, content, media, events, training and operating models."),

                ("Health Sector Transformation Program",
                 "Strategic Communication Senior Advisor, February 2021 to May 2024. Led or coordinated 25+ professionals. Managed communication projects and campaigns with budgets exceeding SAR 42M."),

                ("National Campaign",
                 "One major Health Sector Transformation Program national campaign generated 500M+ media impressions through participation of 30+ government entities and received recognition from the Council of Economic and Development Affairs."),

                ("Awareness Impact",
                 "Contributed to increasing Health Sector Transformation Program brand and initiative awareness from 16% to 78% through integrated transformation communication campaigns."),

                ("Ministry of Health",
                 "Strategic Communication Advisor at the Ministry of Health Vision Realization Office, October 2019 to February 2021. Led teams exceeding 35 professionals and managed communication projects and campaigns with budgets exceeding SAR 65M."),

                ("Change Management",
                 "Designed the first Prosci-aligned Change Management methodology at Saudi national health-sector level and conducted sector-wide change-readiness assessments."),

                ("Health Volunteering",
                 "Launched and managed the Health Volunteering platform, established its media center and supervised Kingdom-wide promotional communication, reaching 600K+ registrations."),

                ("Municipalities and Housing",
                 "PR and Media Consultant and Strategy Team Member at the Ministry of Municipalities and Housing, April 2016 to October 2019. Led a team exceeding 45 professionals and managed municipal transformation campaign budgets exceeding SAR 250M. Municipal transformation awareness reached 45%."),

                ("Earlier Business Experience",
                 "Worked at PAN KINGDOM Holding Company from 2011 to 2015 in business development, Board of Directors secretariat and Chairman's Office management. Earlier public relations and support-services experience at Al Samoully TEX Trading Company in Egypt, 2008 to 2010."),

                ("Selected Projects",
                 "Built communication and marketing functions, operating models, strategies and governance structures. Worked on transformation campaigns, the waste-management ecosystem, a national waste-awareness programme, a municipal inspection programme in NEOM, LEARN Conference content and Asir identity work."),

                ("Expertise",
                 "Strategic and corporate communications; integrated marketing communications; campaign planning; corporate affairs; reputation and brand strategy; Vision 2030 transformation; change management; stakeholder engagement; governance; operating models; KPIs; impact measurement; crisis communication; digital and social media; events; team leadership; training."),

                ("Education",
                 "PhD in Communications, Media and Public Relations, Mansoura University. Master's in Media and Public Relations, Mansoura University. Postgraduate Diploma in Public Relations with Distinction, Cairo University. Degree in Mass Communications, Tanta University, 2006."),

                ("Certifications",
                 "Prosci Certified Change Management Practitioner; founding board member of the Saudi Chapter of ACMP; Lean Six Sigma Green Belt; Certified Trainer, Ain Shams University; TOT and Accredited Trainer, CPD UK; Strategic Communication Thinking, Planning and Execution, Oxford Management Center."),

                ("Languages",
                 "Arabic: Native. English: Professional Working Proficiency.")
            ]

            for category, details in seed:
                conn.execute("""
                    INSERT INTO knowledge
                    (profile_id, category, details, source, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    alaa_id, category, details, CV_SOURCE,
                    datetime.now().isoformat(timespec="seconds")
                ))


init_db()


# ---------------- HPU PROCESSING ----------------

STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "what",
    "how", "why", "into", "about", "create", "make", "develop",
    "project", "decision", "task", "analysis", "profile"
}


def terms(text):
    words = re.findall(r"[a-zA-Z0-9]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOP_WORDS}


def retrieve_knowledge(profile_id, query):
    query_terms = terms(query)

    with db() as conn:
        rows = conn.execute("""
            SELECT category, details, source
            FROM knowledge
            WHERE profile_id = ?
        """, (profile_id,)).fetchall()

    ranked = []
    for category, details, source in rows:
        record_terms = terms(category + " " + details)
        score = len(query_terms.intersection(record_terms))
        if score > 0:
            ranked.append((score, category, details, source))

    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked[:6]


def process_hpu(item_type, title, objective, description,
                id_input, ego_input, superego_input, evidence):

    full_input = " ".join([
        title, objective, description,
        id_input, ego_input, superego_input
    ])

    evidence_text = "\n".join(
        [f"{x[1]}: {x[2]}" for x in evidence]
    )

    text = full_input.lower()
    flags = []
    gaps = []
    criteria = []

    # ID: needs, impulses, opportunities and desired outcomes
    if any(w in text for w in ["opportunity", "growth", "ambition", "want", "gain"]):
        flags.append("Opportunity or desired outcome identified.")

    # EGO: reality, resources, execution and feasibility
    if any(w in text for w in ["budget", "team", "resource", "time", "capacity", "cost"]):
        flags.append("Execution or resource considerations identified.")
    else:
        gaps.append("Resources, budget, ownership or timeline may need clarification.")

    # SUPER-EGO: values, standards, risks and responsibilities
    if any(w in text for w in ["risk", "ethical", "reputation", "compliance", "legal"]):
        flags.append("Risk, responsibility or standards consideration identified.")

    if not description.strip():
        gaps.append("The activity description is missing.")

    if not objective.strip():
        gaps.append("A measurable objective has not been defined.")

    if evidence:
        flags.append(f"{len(evidence)} relevant profile knowledge records retrieved.")
    else:
        gaps.append("No matching profile knowledge was retrieved. Check the profile knowledge base.")

    criteria = [
        "Objective clarity",
        "Evidence and profile relevance",
        "Practical feasibility",
        "Risk and responsibility",
        "Measurable outcomes"
    ]

    if "risk" in text and ("opportunity" in text or "growth" in text):
        recommendation = (
            "Run a small-scale test before wider implementation. "
            "Define success measures, limits and review conditions."
        )
    elif gaps:
        recommendation = (
            "Do not treat the current information as sufficient for a final decision. "
            "Complete the identified evidence and planning gaps, then reassess."
        )
    elif item_type == "Decision":
        recommendation = (
            "Proceed to a documented decision review. Validate the evidence, "
            "compare alternatives and record the accountable decision-maker."
        )
    elif item_type == "Project":
        recommendation = (
            "Develop a project plan with scope, owner, milestones, resources, "
            "risks and measurable success indicators."
        )
    else:
        recommendation = (
            "Continue with the proposed activity and review the results "
            "against the stated objective."
        )

    analysis = {
        "activity_type": item_type,
        "signals": flags,
        "information_gaps": gaps,
        "evaluation_criteria": criteria,
        "profile_evidence": evidence_text,
        "method": "HPU Core local rules and profile knowledge retrieval",
        "limitations": [
            "This prototype uses keyword-based retrieval.",
            "It does not independently verify claims in source documents.",
            "Recommendations are preliminary and require human review."
        ]
    }

    return analysis, recommendation


# ---------------- USER INTERFACE ----------------

st.title(" HPU | Human Processing Unit")
st.caption("Multi-Profile Processing Prototype 0.1")

with db() as conn:
    profiles = conn.execute("""
        SELECT id, name, profile_type, description
        FROM profiles ORDER BY name
    """).fetchall()

profile_map = {f"{p[1]} ({p[2]})": p[0] for p in profiles}

section = st.sidebar.radio(
    "HPU Navigation",
    [
        "Dashboard",
        "Profiles",
        "Create New",
        "Knowledge Base",
        "Activity History",
        "System Architecture"
    ]
)


# ---------------- DASHBOARD ----------------

if section == "Dashboard":
    st.header("HPU Dashboard")

    with db() as conn:
        profile_count = conn.execute(
            "SELECT COUNT(*) FROM profiles"
        ).fetchone()[0]
        activity_count = conn.execute(
            "SELECT COUNT(*) FROM work_items"
        ).fetchone()[0]
        knowledge_count = conn.execute(
            "SELECT COUNT(*) FROM knowledge"
        ).fetchone()[0]

    a, b, c = st.columns(3)
    a.metric("Profiles", profile_count)
    b.metric("Activities", activity_count)
    c.metric("Knowledge records", knowledge_count)

    st.subheader("Available profiles")
    for p in profiles:
        with st.container(border=True):
            st.markdown(f"**{p[1]}**")
            st.caption(f"{p[2]} · {p[3] or ''}")

    st.info(
        "Start by selecting Create New. Choose a profile, "
        "select an activity type and submit it for HPU processing."
    )


# ---------------- PROFILES ----------------

elif section == "Profiles":
    st.header("Profile Management")

    with st.form("new_profile"):
        name = st.text_input("Profile name")
        profile_type = st.selectbox(
            "Profile type",
            ["Person", "Company", "Organisation", "Department", "Other"]
        )
        description = st.text_area("Profile description")
        submitted = st.form_submit_button("Create Profile")

    if submitted:
        if not name.strip():
            st.error("Enter a profile name.")
        else:
            with db() as conn:
                conn.execute("""
                    INSERT INTO profiles
                    (name, profile_type, description, created_at)
                    VALUES (?, ?, ?, ?)
                """, (
                    name.strip(), profile_type, description,
                    datetime.now().isoformat(timespec="seconds")
                ))
            st.success("Profile created. Select it when creating an activity.")
            st.rerun()

    st.subheader("Existing profiles")
    for p in profiles:
        with st.container(border=True):
            st.markdown(f"**{p[1]}**")
            st.write(p[2])
            st.caption(p[3] or "")


# ---------------- CREATE ACTIVITY ----------------

elif section == "Create New":
    st.header("Create a New HPU Activity")
    st.write("Choose the activity and the profile that provides its context.")

    if not profiles:
        st.warning("Create a profile first.")
        st.stop()

    with st.form("create_activity"):
        item_type = st.selectbox(
            "What would you like to create?",
            ["Project", "Decision", "Task", "Analysis", "Other"]
        )

        selected_profile = st.selectbox(
            "Select profile",
            list(profile_map.keys())
        )

        title = st.text_input("Activity title")
        objective = st.text_area("Objective")
        description = st.text_area("Description / situation")

        st.subheader("HPU perspective inputs")

        id_input = st.text_area(
            "ID — needs, desires, opportunities and motivations"
        )
        ego_input = st.text_area(
            "EGO — reality, resources, constraints and practical considerations"
        )
        superego_input = st.text_area(
            "SUPER-EGO — values, standards, responsibilities and risks"
        )

        submitted = st.form_submit_button("Process with HPU")

    if submitted:
        if not title.strip():
            st.error("Enter an activity title.")
        else:
            profile_id = profile_map[selected_profile]

            query = " ".join([
                title, objective, description,
                id_input, ego_input, superego_input
            ])

            evidence = retrieve_knowledge(profile_id, query)

            analysis, recommendation = process_hpu(
                item_type, title, objective, description,
                id_input, ego_input, superego_input, evidence
            )

            with db() as conn:
                conn.execute("""
                    INSERT INTO work_items (
                        profile_id, item_type, title, objective,
                        description, id_input, ego_input, superego_input,
                        analysis, retrieved_evidence, recommendation,
                        status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    profile_id, item_type, title, objective,
                    description, id_input, ego_input, superego_input,
                    json.dumps(analysis, ensure_ascii=False),
                    json.dumps(evidence, ensure_ascii=False),
                    recommendation,
                    "Processed",
                    datetime.now().isoformat(timespec="seconds")
                ))

            st.session_state["last_result"] = {
                "title": title,
                "profile": selected_profile,
                "analysis": analysis,
                "recommendation": recommendation,
                "evidence": evidence
            }

            st.success("HPU processing completed.")

    result = st.session_state.get("last_result")

    if result:
        st.divider()
        st.subheader("HPU Processing Result")
        st.markdown(f"**Activity:** {result['title']}")
        st.markdown(f"**Profile:** {result['profile']}")

        st.markdown("### HPU Recommendation")
        st.write(result["recommendation"])

        st.markdown("### Processing signals")
        for x in result["analysis"]["signals"]:
            st.write("✓", x)

        st.markdown("### Information gaps")
        if result["analysis"]["information_gaps"]:
            for x in result["analysis"]["information_gaps"]:
                st.write("•", x)
        else:
            st.write("No basic information gaps detected by the prototype.")

        st.markdown("### Evaluation criteria")
        for x in result["analysis"]["evaluation_criteria"]:
            st.write("•", x)

        st.markdown("### Retrieved profile knowledge")
        if result["evidence"]:
            for score, category, details, source in result["evidence"]:
                with st.expander(f"{category} · relevance {score}"):
                    st.write(details)
                    st.caption(f"Source: {source}")
        else:
            st.warning("No matching profile records were found.")

        st.markdown("### Prototype limitations")
        for x in result["analysis"]["limitations"]:
            st.caption("• " + x)


# ---------------- KNOWLEDGE BASE ----------------

elif section == "Knowledge Base":
    st.header("Profile Knowledge Base")

    if not profiles:
        st.warning("Create a profile first.")
        st.stop()

    selected_profile = st.selectbox(
        "Choose profile",
        list(profile_map.keys()),
        key="knowledge_profile"
    )
    profile_id = profile_map[selected_profile]

    with st.form("add_knowledge"):
        category = st.text_input("Knowledge category")
        details = st.text_area("Information / evidence")
        source = st.text_input("Source", value="User-provided information")
        add = st.form_submit_button("Add knowledge record")

    if add:
        if category.strip() and details.strip():
            with db() as conn:
                conn.execute("""
                    INSERT INTO knowledge
                    (profile_id, category, details, source, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    profile_id, category, details, source,
                    datetime.now().isoformat(timespec="seconds")
                ))
            st.success("Knowledge record added.")
            st.rerun()
        else:
            st.error("Enter both a category and information.")

    with db() as conn:
        records = conn.execute("""
            SELECT category, details, source
            FROM knowledge
            WHERE profile_id = ?
            ORDER BY category
        """, (profile_id,)).fetchall()

    st.subheader(f"Knowledge records: {len(records)}")
    for category, details, source in records:
        with st.expander(category):
            st.write(details)
            st.caption("Source: " + (source or "Not specified"))


# ---------------- HISTORY ----------------

elif section == "Activity History":
    st.header("HPU Activity History")

    with db() as conn:
        rows = conn.execute("""
            SELECT w.id, p.name, w.item_type, w.title,
                   w.recommendation, w.status, w.created_at
            FROM work_items w
            JOIN profiles p ON p.id = w.profile_id
            ORDER BY w.id DESC
        """).fetchall()

    if not rows:
        st.info("No activities have been processed yet.")
    else:
        for row in rows:
            with st.expander(
                f"#{row[0]} · {row[2]} · {row[3]} · {row[1]}"
            ):
                st.write("**Profile:**", row[1])
                st.write("**Status:**", row[5])
                st.write("**Recommendation:**", row[4])
                st.caption(row[6])


# ---------------- ARCHITECTURE ----------------

elif section == "System Architecture":
    st.header("HPU Architecture")

    st.markdown("""
    **1. Profiles**
    - People
    - Companies
    - Organisations
    - Departments

    **2. Profile knowledge**
    - Identity and background
    - Experience and expertise
    - Objectives and constraints
    - Evidence and source materials
    - Previous activities and results

    **3. Activity creation**
    - Projects
    - Decisions
    - Tasks
    - Analysis
    - Other activities

    **4. HPU Core**
    - Profile knowledge retrieval
    - ID / EGO / SUPER-EGO inputs
    - Evidence-gap identification
    - Evaluation criteria
    - Preliminary recommendations
    - Activity history

    **5. Optional AI integration**
    - Not required for this prototype
    - Can be connected through a replaceable provider layer later
    """)

    st.warning(
        "This version is a local rule-based prototype. "
        "It demonstrates the profile-to-activity workflow, "
        "not the complete commercial HPU architecture."
    )
