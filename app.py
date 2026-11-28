import streamlit as st
import sqlite3
import json
import re
import os
import base64
from datetime import datetime, date
from typing import Optional

DB = "hpu_platform.db"
CV_SOURCE = "Alaa Zahran Executive Detailed CV 2026"

st.set_page_config(
    page_title="HPU | Intelligence & Content Studio",
    page_icon="🧠",
    layout="wide"
)

# ============================================================
# DATABASE: preserve the original HPU tables and add new tables
# ============================================================

def db():
    return sqlite3.connect(DB, check_same_thread=False)


def now():
    return datetime.now().isoformat(timespec="seconds")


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

        # New tables. These do not replace or delete existing HPU records.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS content_assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                campaign TEXT,
                title TEXT,
                platform TEXT,
                content_type TEXT,
                objective TEXT,
                audience TEXT,
                tone TEXT,
                content TEXT,
                hpu_evaluation TEXT,
                status TEXT DEFAULT 'Draft',
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS performance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                content_id INTEGER,
                metric_date TEXT,
                platform TEXT,
                impressions INTEGER DEFAULT 0,
                reach INTEGER DEFAULT 0,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                clicks INTEGER DEFAULT 0,
                conversions INTEGER DEFAULT 0,
                spend REAL DEFAULT 0,
                notes TEXT,
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ai_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER,
                operation TEXT,
                provider TEXT,
                model TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                estimated_cost REAL DEFAULT 0,
                currency TEXT DEFAULT 'USD',
                status TEXT,
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                name TEXT,
                objective TEXT,
                audience TEXT,
                platforms TEXT,
                start_date TEXT,
                end_date TEXT,
                budget REAL DEFAULT 0,
                status TEXT DEFAULT 'Planning',
                created_at TEXT
            )
        """)

        # Seed Dr. Alaa only when no profile exists, as in the original app.
        count = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
        if count == 0:
            conn.execute("""
                INSERT INTO profiles (name, profile_type, description, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                "Dr. Alaa Zahran",
                "Person",
                "Strategic and corporate communications executive. First HPU demonstration profile.",
                now()
            ))

        alaa_row = conn.execute(
            "SELECT id FROM profiles WHERE name = ? ORDER BY id LIMIT 1",
            ("Dr. Alaa Zahran",)
        ).fetchone()

        if alaa_row:
            alaa_id = alaa_row[0]
            knowledge_count = conn.execute(
                "SELECT COUNT(*) FROM knowledge WHERE profile_id = ?",
                (alaa_id,)
            ).fetchone()[0]

            if knowledge_count == 0:
                seed = [
                    ("Executive Profile", "Strategic and corporate communications executive with 19+ years of experience across Saudi government, Vision 2030 transformation, consulting and events. Specialties include strategic communication, integrated marketing communication, reputation, brand management, programme leadership and executive advisory."),
                    ("Current Role", "Operations Director at SUMMIT Events & Exhibitions, November 2025 to present. Leads a 25-person multidisciplinary team and oversees client projects, events, exhibitions, marketing communication, creative production, suppliers, delivery governance and client relationships."),
                    ("Nahj Arabia", "General Manager and Partner, June 2024 to November 2025. Managed 60+ professionals across company and client-project teams, consulting, communications, content, media, events, training and operating models."),
                    ("Health Sector Transformation Program", "Strategic Communication Senior Advisor, February 2021 to May 2024. Led or coordinated 25+ professionals. Managed communication projects and campaigns with budgets exceeding SAR 42M."),
                    ("National Campaign", "One major Health Sector Transformation Program national campaign generated 500M+ media impressions through participation of 30+ government entities and received recognition from the Council of Economic and Development Affairs."),
                    ("Awareness Impact", "Contributed to increasing Health Sector Transformation Program brand and initiative awareness from 16% to 78% through integrated transformation communication campaigns."),
                    ("Ministry of Health", "Strategic Communication Advisor at the Ministry of Health Vision Realization Office, October 2019 to February 2021. Led teams exceeding 35 professionals and managed communication projects and campaigns with budgets exceeding SAR 65M."),
                    ("Change Management", "Designed the first Prosci-aligned Change Management methodology at Saudi national health-sector level and conducted sector-wide change-readiness assessments."),
                    ("Health Volunteering", "Launched and managed the Health Volunteering platform, established its media center and supervised Kingdom-wide promotional communication, reaching 600K+ registrations."),
                    ("Municipalities and Housing", "PR and Media Consultant and Strategy Team Member at the Ministry of Municipalities and Housing, April 2016 to October 2019. Led a team exceeding 45 professionals and managed municipal transformation campaign budgets exceeding SAR 250M. Municipal transformation awareness reached 45%."),
                    ("Earlier Business Experience", "Worked at PAN KINGDOM Holding Company from 2011 to 2015 in business development, Board of Directors secretariat and Chairman's Office management. Earlier public relations and support-services experience at Al Samoully TEX Trading Company in Egypt, 2008 to 2010."),
                    ("Selected Projects", "Built communication and marketing functions, operating models, strategies and governance structures. Worked on transformation campaigns, the waste-management ecosystem, a national waste-awareness programme, a municipal inspection programme in NEOM, LEARN Conference content and Asir identity work."),
                    ("Expertise", "Strategic and corporate communications; integrated marketing communications; campaign planning; corporate affairs; reputation and brand strategy; Vision 2030 transformation; change management; stakeholder engagement; governance; operating models; KPIs; impact measurement; crisis communication; digital and social media; events; team leadership; training."),
                    ("Education", "PhD in Communications, Media and Public Relations, Mansoura University. Master's in Media and Public Relations, Mansoura University. Postgraduate Diploma in Public Relations with Distinction, Cairo University. Degree in Mass Communications, Tanta University, 2006."),
                    ("Certifications", "Prosci Certified Change Management Practitioner; founding board member of the Saudi Chapter of ACMP; Lean Six Sigma Green Belt; Certified Trainer, Ain Shams University; TOT and Accredited Trainer, CPD UK; Strategic Communication Thinking, Planning and Execution, Oxford Management Center."),
                    ("Languages", "Arabic: Native. English: Professional Working Proficiency.")
                ]
                for category, details in seed:
                    conn.execute("""
                        INSERT INTO knowledge
                        (profile_id, category, details, source, created_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (alaa_id, category, details, CV_SOURCE, now()))


init_db()


# ============================================================
# HPU CORE: retrieval, evaluation and transparent scoring
# ============================================================

STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "what",
    "how", "why", "into", "about", "create", "make", "develop",
    "project", "decision", "task", "analysis", "profile", "post",
    "content", "write", "generate", "please", "your", "their"
}


def terms(text):
    words = re.findall(r"[a-zA-Z0-9]+", (text or "").lower())
    return {w for w in words if len(w) > 2 and w not in STOP_WORDS}


def get_profiles():
    with db() as conn:
        return conn.execute("""
            SELECT id, name, profile_type, description
            FROM profiles ORDER BY name
        """).fetchall()


def retrieve_knowledge(profile_id, query, limit=8):
    query_terms = terms(query)
    with db() as conn:
        rows = conn.execute("""
            SELECT category, details, source
            FROM knowledge WHERE profile_id = ?
        """, (profile_id,)).fetchall()

    ranked = []
    for category, details, source in rows:
        record_terms = terms((category or "") + " " + (details or ""))
        score = len(query_terms.intersection(record_terms))
        if score:
            ranked.append((score, category, details, source))
    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked[:limit]


def profile_context(profile_id, query, limit=10):
    records = retrieve_knowledge(profile_id, query, limit)
    return records, "\n".join(
        f"- {category}: {details} [Source: {source or 'Not specified'}]"
        for _, category, details, source in records
    )


def hpu_evaluate_content(content, objective, audience, profile_records, required_tone):
    """A transparent preliminary rules check, not an independent fact-check."""
    checks = []
    text = (content or "").strip()
    word_count = len(text.split())
    objective_present = bool((objective or "").strip())
    audience_present = bool((audience or "").strip())
    evidence_present = bool(profile_records)

    checks.append(("Content produced", bool(text), "A draft exists." if text else "No content was produced."))
    checks.append(("Objective defined", objective_present, "An objective was supplied." if objective_present else "Define a measurable objective."))
    checks.append(("Audience defined", audience_present, "An audience was supplied." if audience_present else "Specify the intended audience."))
    checks.append(("Profile evidence retrieved", evidence_present, f"{len(profile_records)} profile knowledge records were retrieved." if evidence_present else "No matching profile evidence was retrieved."))
    checks.append(("Length check", word_count >= 30, f"{word_count} words; review whether this is sufficient for the selected format."))

    score = round(sum(1 for _, passed, _ in checks if passed) / max(len(checks), 1) * 100)
    gaps = [detail for _, passed, detail in checks if not passed]
    passed = [name for name, ok, _ in checks if ok]
    evaluation = {
        "preliminary_score": score,
        "checks": [{"criterion": n, "passed": bool(ok), "detail": d} for n, ok, d in checks],
        "passed_checks": passed,
        "gaps": gaps,
        "tone_requested": required_tone,
        "word_count": word_count,
        "limitations": [
            "This is a rule-based quality review, not a guarantee of accuracy.",
            "Profile facts should be checked against original source documents before publication.",
            "Human approval is required before external publishing."
        ]
    }
    if score >= 80:
        recommendation = "Draft is ready for human editorial review. Verify factual claims, brand alignment and platform requirements before approval."
    elif score >= 60:
        recommendation = "Draft is usable as a working version, but resolve the identified gaps before approval."
    else:
        recommendation = "Do not approve yet. Improve the brief, profile evidence or draft and run the HPU review again."
    return evaluation, recommendation


def local_content_draft(content_type, platform, profile_name, objective, audience, tone, brief, evidence_text, language):
    """Fallback draft when no OpenAI key is configured."""
    if language == "Arabic":
        return f"""عنوان مقترح: {brief or objective}

الهدف: {objective}
الجمهور: {audience}
النبرة: {tone}

مسودة أولية:
في عالم تتسارع فيه التغييرات، لا تتحقق النتائج بمجرد تنفيذ الأنشطة، بل من خلال وضوح الهدف، وفهم الجمهور، وربط الرسائل بالأثر القابل للقياس.

ينطلق هذا المحتوى من خبرات {profile_name} والسياق المتاح، مع التركيز على تقديم قيمة عملية للجمهور ودعوة واضحة للتفاعل.

دعوة للتفاعل: ما المؤشر الذي تعتمدون عليه لقياس نجاح هذا النوع من المبادرات؟

#التواصل_الاستراتيجي #قياس_الأثر

ملاحظة تحريرية: هذه مسودة محلية تجريبية وليست توليداً بواسطة OpenAI. راجع الحقائق والأرقام قبل النشر."""
    return f"""Proposed headline: {brief or objective}

Objective: {objective}
Audience: {audience}
Tone: {tone}

Draft:
Strong communication is not measured by activity alone. It starts with a clear objective, a defined audience and a deliberate connection between the message and the outcome.

Drawing on the available profile context for {profile_name}, this {content_type.lower()} is intended to provide practical value, encourage informed discussion and connect the subject to measurable impact.

A useful question for the audience: Which indicator do you use to determine whether communication has created meaningful change?

#StrategicCommunication #ImpactMeasurement

Editorial note: This is a local demonstration draft, not OpenAI-generated content. Verify all facts and figures before publication."""


# ============================================================
# OPENAI: optional provider integration
# ============================================================

def get_openai_key():
    key = ""
    try:
        key = st.secrets.get("OPENAI_API_KEY", "")
    except Exception:
        pass
    return key or os.getenv("OPENAI_API_KEY", "")


def call_openai_text(api_key, model, system_prompt, user_prompt):
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=model,
        instructions=system_prompt,
        input=user_prompt
    )
    text_output = getattr(response, "output_text", "") or ""
    usage = getattr(response, "usage", None)
    input_tokens = getattr(usage, "input_tokens", 0) if usage else 0
    output_tokens = getattr(usage, "output_tokens", 0) if usage else 0
    return text_output, int(input_tokens or 0), int(output_tokens or 0)


def record_ai_usage(profile_id, operation, model, input_tokens=0, output_tokens=0, estimated_cost=0.0, status="Success"):
    with db() as conn:
        conn.execute("""
            INSERT INTO ai_usage
            (profile_id, operation, provider, model, input_tokens, output_tokens,
             estimated_cost, currency, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'USD', ?, ?)
        """, (profile_id, operation, "OpenAI", model, input_tokens,
              output_tokens, estimated_cost, status, now()))


def save_content(profile_id, campaign, title, platform, content_type, objective,
                 audience, tone, content, evaluation):
    with db() as conn:
        cur = conn.execute("""
            INSERT INTO content_assets
            (profile_id, campaign, title, platform, content_type, objective,
             audience, tone, content, hpu_evaluation, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Draft', ?)
        """, (profile_id, campaign, title, platform, content_type, objective,
              audience, tone, content, json.dumps(evaluation, ensure_ascii=False), now()))
        return cur.lastrowid


# ============================================================
# NAVIGATION AND COMMON PROFILE SELECTOR
# ============================================================

profiles = get_profiles()
profile_map = {f"{p[1]} ({p[2]})": p[0] for p in profiles}

section = st.sidebar.radio(
    "HPU Navigation",
    [
        "Dashboard",
        "Profiles",
        "Create New",
        "Knowledge Base",
        "Content Studio",
        "Content Library",
        "Campaign Planner",
        "Performance Centre",
        "AI Usage & Settings",
        "Activity History",
        "System Architecture"
    ]
)

st.sidebar.divider()
st.sidebar.caption("HPU Core remains independent of AI.")
st.sidebar.caption("AI features are optional and replaceable.")


# ============================================================
# DASHBOARD
# ============================================================

if section == "Dashboard":
    st.title("🧠 HPU | Intelligence & Operations Centre")
    st.caption("Human Processing Unit — profile intelligence, evaluation and creative operations.")

    with db() as conn:
        p_count = conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
        a_count = conn.execute("SELECT COUNT(*) FROM work_items").fetchone()[0]
        k_count = conn.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0]
        c_count = conn.execute("SELECT COUNT(*) FROM content_assets").fetchone()[0]
        campaign_count = conn.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]
        usage_count = conn.execute("SELECT COUNT(*) FROM ai_usage").fetchone()[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Profiles", p_count)
    c2.metric("HPU activities", a_count)
    c3.metric("Knowledge records", k_count)
    c4, c5, c6 = st.columns(3)
    c4.metric("Content drafts", c_count)
    c5.metric("Campaigns", campaign_count)
    c6.metric("AI operations logged", usage_count)

    st.subheader("Profiles")
    for p in profiles:
        with st.container(border=True):
            st.markdown(f"**{p[1]}** · {p[2]}")
            st.caption(p[3] or "")

    st.info("Recommended demonstration: select a profile → open Content Studio → generate a draft → review HPU evaluation → save it → record performance.")


# ============================================================
# PROFILE MANAGEMENT
# ============================================================

elif section == "Profiles":
    st.title("Profile Management")
    with st.form("new_profile"):
        name = st.text_input("Profile name")
        ptype = st.selectbox("Profile type", ["Person", "Company", "Organisation", "Department", "Other"])
        description = st.text_area("Profile description")
        submitted = st.form_submit_button("Create Profile")
    if submitted:
        if not name.strip():
            st.error("Enter a profile name.")
        else:
            with db() as conn:
                conn.execute("""
                    INSERT INTO profiles (name, profile_type, description, created_at)
                    VALUES (?, ?, ?, ?)
                """, (name.strip(), ptype, description, now()))
            st.success("Profile created.")
            st.rerun()

    st.subheader("Existing profiles")
    for p in profiles:
        with st.container(border=True):
            st.markdown(f"**{p[1]}**")
            st.write(p[2])
            st.caption(p[3] or "")


# ============================================================
# CREATE HPU ACTIVITY
# ============================================================

elif section == "Create New":
    st.title("Create a New HPU Activity")
    if not profiles:
        st.warning("Create a profile first.")
        st.stop()

    with st.form("create_activity"):
        item_type = st.selectbox("Activity type", ["Project", "Decision", "Task", "Analysis", "Other"])
        selected_profile = st.selectbox("Profile", list(profile_map.keys()))
        title = st.text_input("Activity title")
        objective = st.text_area("Objective")
        description = st.text_area("Description / situation")
        st.subheader("HPU perspective inputs")
        id_input = st.text_area("ID — needs, desires, opportunities and motivations")
        ego_input = st.text_area("EGO — reality, resources, constraints and practical considerations")
        superego_input = st.text_area("SUPER-EGO — values, standards, responsibilities and risks")
        submitted = st.form_submit_button("Process with HPU")

    if submitted:
        if not title.strip():
            st.error("Enter an activity title.")
        else:
            pid = profile_map[selected_profile]
            query = " ".join([title, objective, description, id_input, ego_input, superego_input])
            evidence = retrieve_knowledge(pid, query)
            full = (title + " " + objective + " " + description + " " + id_input + " " + ego_input + " " + superego_input).lower()
            signals, gaps = [], []
            if any(x in full for x in ["opportunity", "growth", "ambition", "want", "gain"]):
                signals.append("Opportunity or desired outcome identified.")
            if any(x in full for x in ["budget", "team", "resource", "time", "capacity", "cost"]):
                signals.append("Execution or resource considerations identified.")
            else:
                gaps.append("Clarify resources, budget, ownership and timeline.")
            if any(x in full for x in ["risk", "ethical", "reputation", "compliance", "legal"]):
                signals.append("Risk, responsibility or standards consideration identified.")
            if not objective.strip():
                gaps.append("A measurable objective has not been defined.")
            if not description.strip():
                gaps.append("The activity description is missing.")
            if evidence:
                signals.append(f"{len(evidence)} relevant profile knowledge records retrieved.")
            else:
                gaps.append("No matching profile knowledge was retrieved.")
            recommendation = (
                "Complete the identified planning and evidence gaps, then reassess."
                if gaps else
                "Proceed to a documented review, validate evidence and compare alternatives before approval."
            )
            analysis = {
                "signals": signals, "information_gaps": gaps,
                "evaluation_criteria": ["Objective clarity", "Evidence relevance", "Feasibility", "Risk", "Measurable outcomes"],
                "method": "HPU Core local rules and keyword-based profile retrieval",
                "limitations": ["Preliminary rule-based assessment.", "No independent source verification.", "Human review required."]
            }
            with db() as conn:
                conn.execute("""
                    INSERT INTO work_items
                    (profile_id, item_type, title, objective, description, id_input,
                     ego_input, superego_input, analysis, retrieved_evidence,
                     recommendation, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (pid, item_type, title, objective, description, id_input, ego_input,
                      superego_input, json.dumps(analysis, ensure_ascii=False),
                      json.dumps(evidence, ensure_ascii=False), recommendation, "Processed", now()))
            st.success("HPU activity processed and saved.")
            st.subheader("HPU Recommendation")
            st.write(recommendation)
            st.subheader("Signals")
            for item in signals:
                st.write("✓", item)
            st.subheader("Information gaps")
            for item in gaps:
                st.write("•", item)
            st.subheader("Retrieved profile evidence")
            for score, category, details, source in evidence:
                with st.expander(f"{category} · relevance {score}"):
                    st.write(details)
                    st.caption(source or "Source not specified")


# ============================================================
# KNOWLEDGE BASE
# ============================================================

elif section == "Knowledge Base":
    st.title("Profile Knowledge Base")
    if not profiles:
        st.warning("Create a profile first.")
        st.stop()
    selected = st.selectbox("Choose profile", list(profile_map.keys()), key="kb_profile")
    pid = profile_map[selected]

    with st.form("add_knowledge"):
        category = st.text_input("Knowledge category")
        details = st.text_area("Information / evidence")
        source = st.text_input("Source", value="User-provided information")
        add = st.form_submit_button("Add knowledge record")
    if add:
        if category.strip() and details.strip():
            with db() as conn:
                conn.execute("""
                    INSERT INTO knowledge (profile_id, category, details, source, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (pid, category, details, source, now()))
            st.success("Knowledge record added.")
            st.rerun()
        else:
            st.error("Enter both a category and information.")

    with db() as conn:
        records = conn.execute("""
            SELECT category, details, source FROM knowledge
            WHERE profile_id = ? ORDER BY category
        """, (pid,)).fetchall()
    st.caption(f"{len(records)} records")
    for cat, details, source in records:
        with st.expander(cat or "Untitled"):
            st.write(details)
            st.caption(source or "Source not specified")


# ============================================================
# CONTENT STUDIO
# ============================================================

elif section == "Content Studio":
    st.title("🎬 HPU Content Studio")
    st.caption("Profile-aware content generation, followed by a separate HPU quality review.")

    if not profiles:
        st.warning("Create a profile first.")
        st.stop()

    api_key = get_openai_key()
    ai_available = bool(api_key)
    if ai_available:
        st.success("OpenAI key detected. AI generation is available.")
    else:
        st.warning("OpenAI key not detected. HPU local demo mode is available; add an API key in Streamlit Secrets to enable OpenAI.")

    with st.form("content_brief"):
        selected = st.selectbox("Profile", list(profile_map.keys()), key="studio_profile")
        pid = profile_map[selected]
        campaign = st.text_input("Campaign / project name", placeholder="e.g. Strategic Communication Leadership")
        content_type = st.selectbox(
            "Content format",
            ["LinkedIn post", "Instagram caption", "Facebook post", "X post",
             "Article", "Press release", "Video script", "Podcast outline",
             "Carousel outline", "Email newsletter", "Content calendar"]
        )
        platform = st.selectbox("Primary platform", ["LinkedIn", "Instagram", "Facebook", "X", "YouTube", "Website", "Email", "Multi-platform"])
        language = st.selectbox("Language", ["English", "Arabic", "Bilingual"])
        objective = st.text_area("Communication objective", placeholder="What should this content achieve?")
        audience = st.text_input("Target audience", placeholder="e.g. CEOs, communication leaders, public-sector decision makers")
        tone = st.selectbox("Tone of voice", ["Executive and authoritative", "Thought leadership", "Educational", "Inspirational", "Analytical", "Conversational", "Formal institutional"])
        brief = st.text_area("Topic / creative brief", placeholder="Describe the subject, message, desired angle and call to action.")
        key_points = st.text_area("Required points, facts or constraints", placeholder="Include mandatory messages, facts to avoid, disclaimers or references.")
        use_ai = st.checkbox("Use OpenAI to generate the content", value=ai_available, disabled=not ai_available)
        model = st.text_input("OpenAI text model", value="gpt-4.1-mini", disabled=not use_ai)
        submitted = st.form_submit_button("Generate content with HPU")

    if submitted:
        if not objective.strip() or not brief.strip():
            st.error("Enter both an objective and a topic / creative brief.")
        else:
            pid = profile_map[selected]
            query = " ".join([objective, audience, brief, key_points, content_type, platform])
            records, evidence_text = profile_context(pid, query)
            profile_name = selected.split(" (")[0]

            system_prompt = """You are the content production assistant connected to HPU.
Use only the supplied profile context for claims about the person or organisation.
Never invent achievements, statistics, awards, clients, credentials or quotations.
If a requested fact is not supported by the supplied context, mark it [VERIFY] or omit it.
Create polished, useful, platform-appropriate content. Follow the requested language and tone.
Return the content itself with useful headings where appropriate, followed by a short section titled
'Editorial checks' listing claims that need human verification. Do not claim that content has been published."""

            user_prompt = f"""
PROFILE: {profile_name}
PROFILE EVIDENCE:
{evidence_text or "No matching profile evidence was retrieved."}

CONTENT FORMAT: {content_type}
PLATFORM: {platform}
LANGUAGE: {language}
OBJECTIVE: {objective}
TARGET AUDIENCE: {audience}
TONE: {tone}
CREATIVE BRIEF: {brief}
REQUIRED POINTS / CONSTRAINTS: {key_points}

Produce a complete, polished draft suitable for human review. Adapt length and structure to the format.
For a content calendar, provide a practical 7-day calendar in a table-like list.
For a video script, include hook, scenes, voice-over and closing call to action.
For a carousel, provide slide-by-slide copy and a visual direction for each slide.
"""

            with st.spinner("HPU is retrieving profile context and preparing the content..."):
                generated = ""
                in_tokens = out_tokens = 0
                engine = "HPU local fallback"
                if use_ai and api_key:
                    try:
                        generated, in_tokens, out_tokens = call_openai_text(
                            api_key, model.strip() or "gpt-4.1-mini", system_prompt, user_prompt
                        )
                        if not generated.strip():
                            raise RuntimeError("The AI provider returned an empty response.")
                        engine = f"OpenAI · {model}"
                        record_ai_usage(pid, f"Content generation: {content_type}", model,
                                        in_tokens, out_tokens, 0.0, "Success")
                    except Exception as exc:
                        st.error(f"OpenAI generation failed: {exc}")
                        generated = local_content_draft(content_type, platform, profile_name,
                                                        objective, audience, tone, brief,
                                                        evidence_text, language if language != "Bilingual" else "English")
                        engine = "HPU local fallback after AI error"
                        record_ai_usage(pid, f"Content generation: {content_type}", model,
                                        status="Failed")
                else:
                    generated = local_content_draft(content_type, platform, profile_name,
                                                    objective, audience, tone, brief,
                                                    evidence_text, language if language != "Bilingual" else "English")

            evaluation, recommendation = hpu_evaluate_content(
                generated, objective, audience, records, tone
            )
            st.session_state["generated_content_result"] = {
                "profile_id": pid, "profile": profile_name, "campaign": campaign,
                "title": brief[:120], "platform": platform, "content_type": content_type,
                "objective": objective, "audience": audience, "tone": tone,
                "content": generated, "evaluation": evaluation,
                "recommendation": recommendation, "engine": engine
            }

    result = st.session_state.get("generated_content_result")
    if result:
        st.divider()
        st.subheader("Generated content")
        st.caption(f"{result['profile']} · {result['platform']} · {result['engine']}")
        st.markdown(result["content"])
        st.download_button(
            "Download content as Markdown",
            data=result["content"],
            file_name="hpu_generated_content.md",
            mime="text/markdown"
        )
        st.subheader("HPU content evaluation")
        score = result["evaluation"]["preliminary_score"]
        st.metric("Preliminary HPU quality checklist", f"{score}/100")
        st.progress(score / 100)
        st.write(result["recommendation"])
        for check in result["evaluation"]["checks"]:
            st.write(("✅ " if check["passed"] else "⚠️ ") + check["criterion"] + ": " + check["detail"])
        with st.expander("HPU evaluation limitations"):
            for item in result["evaluation"]["limitations"]:
                st.write("•", item)

        if st.button("Save draft to HPU Content Library", type="primary"):
            asset_id = save_content(
                result["profile_id"], result["campaign"], result["title"],
                result["platform"], result["content_type"], result["objective"],
                result["audience"], result["tone"], result["content"],
                result["evaluation"]
            )
            st.success(f"Draft saved to Content Library. Record #{asset_id}.")


# ============================================================
# CONTENT LIBRARY
# ============================================================

elif section == "Content Library":
    st.title("Content Library")
    if not profiles:
        st.info("No profiles available.")
        st.stop()
    selected = st.selectbox("Filter by profile", ["All profiles"] + list(profile_map.keys()), key="library_profile")
    with db() as conn:
        if selected == "All profiles":
            rows = conn.execute("""
                SELECT c.id, p.name, c.title, c.platform, c.content_type, c.status, c.created_at, c.content
                FROM content_assets c JOIN profiles p ON p.id=c.profile_id
                ORDER BY c.id DESC
            """).fetchall()
        else:
            rows = conn.execute("""
                SELECT c.id, p.name, c.title, c.platform, c.content_type, c.status, c.created_at, c.content
                FROM content_assets c JOIN profiles p ON p.id=c.profile_id
                WHERE c.profile_id=? ORDER BY c.id DESC
            """, (profile_map[selected],)).fetchall()

    if not rows:
        st.info("No saved content yet. Generate a draft in Content Studio and save it.")
    for row in rows:
        with st.expander(f"#{row[0]} · {row[2]} · {row[1]} · {row[5]}"):
            st.caption(f"{row[3]} · {row[4]} · {row[6]}")
            st.markdown(row[7] or "")
            new_status = st.selectbox(
                "Editorial status", ["Draft", "In Review", "Approved", "Rejected", "Published"],
                index=["Draft", "In Review", "Approved", "Rejected", "Published"].index(row[5]) if row[5] in ["Draft", "In Review", "Approved", "Rejected", "Published"] else 0,
                key=f"status_{row[0]}"
            )
            if st.button("Update status", key=f"update_{row[0]}"):
                with db() as conn:
                    conn.execute("UPDATE content_assets SET status=? WHERE id=?", (new_status, row[0]))
                st.success("Status updated.")
                st.rerun()
            st.download_button(
                "Download this draft",
                data=row[7] or "",
                file_name=f"hpu_content_{row[0]}.md",
                mime="text/markdown",
                key=f"download_{row[0]}"
            )


# ============================================================
# CAMPAIGN PLANNER
# ============================================================

elif section == "Campaign Planner":
    st.title("Campaign Planner")
    if not profiles:
        st.warning("Create a profile first.")
        st.stop()
    with st.form("campaign_form"):
        selected = st.selectbox("Profile", list(profile_map.keys()), key="campaign_profile")
        name = st.text_input("Campaign name")
        objective = st.text_area("Campaign objective")
        audience = st.text_input("Target audience")
        platforms = st.multiselect("Platforms", ["LinkedIn", "Instagram", "Facebook", "X", "YouTube", "Website", "Email"])
        start = st.date_input("Start date", value=date.today())
        end = st.date_input("End date", value=date.today())
        budget = st.number_input("Planned budget (optional)", min_value=0.0, step=100.0)
        submit_campaign = st.form_submit_button("Save campaign")
    if submit_campaign:
        if not name.strip() or not objective.strip():
            st.error("Campaign name and objective are required.")
        elif end < start:
            st.error("End date cannot be earlier than start date.")
        else:
            with db() as conn:
                conn.execute("""
                    INSERT INTO campaigns
                    (profile_id, name, objective, audience, platforms, start_date,
                     end_date, budget, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Planning', ?)
                """, (profile_map[selected], name, objective, audience,
                      json.dumps(platforms), str(start), str(end), budget, now()))
            st.success("Campaign saved.")
            st.rerun()

    with db() as conn:
        rows = conn.execute("""
            SELECT c.id, p.name, c.name, c.objective, c.audience, c.platforms,
                   c.start_date, c.end_date, c.budget, c.status
            FROM campaigns c JOIN profiles p ON p.id=c.profile_id
            ORDER BY c.id DESC
        """).fetchall()
    st.subheader("Campaign records")
    for r in rows:
        with st.expander(f"#{r[0]} · {r[2]} · {r[1]}"):
            st.write("Objective:", r[3])
            st.write("Audience:", r[4])
            st.write("Platforms:", ", ".join(json.loads(r[5] or "[]")))
            st.write(f"Dates: {r[6]} to {r[7]}")
            st.write(f"Budget: {r[8]:,.2f}")
            st.write("Status:", r[9])


# ============================================================
# PERFORMANCE CENTRE
# ============================================================

elif section == "Performance Centre":
    st.title("Performance Centre")
    st.caption("Enter real platform results manually until authorised live integrations are configured.")
    if not profiles:
        st.warning("Create a profile first.")
        st.stop()

    with db() as conn:
        assets = conn.execute("""
            SELECT id, title FROM content_assets ORDER BY id DESC
        """).fetchall()
    asset_map = {"Not linked to a saved content item": None}
    asset_map.update({f"#{a[0]} · {a[1]}": a[0] for a in assets})

    with st.form("performance_form"):
        selected = st.selectbox("Profile", list(profile_map.keys()), key="perf_profile")
        linked = st.selectbox("Content item (optional)", list(asset_map.keys()))
        metric_date = st.date_input("Measurement date", value=date.today())
        platform = st.selectbox("Platform", ["LinkedIn", "Instagram", "Facebook", "X", "YouTube", "Website", "Other"])
        cols = st.columns(4)
        impressions = cols[0].number_input("Impressions", min_value=0, step=1)
        reach = cols[1].number_input("Reach", min_value=0, step=1)
        likes = cols[2].number_input("Likes", min_value=0, step=1)
        comments = cols[3].number_input("Comments", min_value=0, step=1)
        cols2 = st.columns(4)
        shares = cols2[0].number_input("Shares", min_value=0, step=1)
        clicks = cols2[1].number_input("Clicks", min_value=0, step=1)
        conversions = cols2[2].number_input("Conversions", min_value=0, step=1)
        spend = cols2[3].number_input("Spend (USD)", min_value=0.0, step=1.0)
        notes = st.text_area("Notes / source of measurement")
        save_metrics = st.form_submit_button("Save performance record")
    if save_metrics:
        with db() as conn:
            conn.execute("""
                INSERT INTO performance_records
                (profile_id, content_id, metric_date, platform, impressions, reach,
                 likes, comments, shares, clicks, conversions, spend, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (profile_map[selected], asset_map[linked], str(metric_date), platform,
                  impressions, reach, likes, comments, shares, clicks, conversions,
                  spend, notes, now()))
        st.success("Performance record saved.")
        st.rerun()

    with db() as conn:
        rows = conn.execute("""
            SELECT p.name, metric_date, platform, impressions, reach, likes,
                   comments, shares, clicks, conversions, spend, notes
            FROM performance_records r JOIN profiles p ON p.id=r.profile_id
            ORDER BY r.id DESC
        """).fetchall()
    if rows:
        st.subheader("Recorded results")
        st.dataframe([
            {"Profile": r[0], "Date": r[1], "Platform": r[2], "Impressions": r[3],
             "Reach": r[4], "Likes": r[5], "Comments": r[6], "Shares": r[7],
             "Clicks": r[8], "Conversions": r[9], "Spend USD": r[10], "Notes": r[11]}
            for r in rows
        ], use_container_width=True)
        total_impressions = sum(r[3] or 0 for r in rows)
        total_engagements = sum((r[5] or 0)+(r[6] or 0)+(r[7] or 0) for r in rows)
        x, y = st.columns(2)
        x.metric("Recorded impressions", f"{total_impressions:,}")
        y.metric("Recorded engagements", f"{total_engagements:,}")
    else:
        st.info("No performance measurements recorded yet.")


# ============================================================
# AI USAGE AND SETTINGS
# ============================================================

elif section == "AI Usage & Settings":
    st.title("AI Integration & Usage")
    st.write("OpenAI is an optional provider. HPU Core and the local content fallback continue to work without it.")
    api_key = get_openai_key()
    if api_key:
        st.success("OPENAI_API_KEY is configured.")
    else:
        st.warning("OPENAI_API_KEY is not configured.")

    st.markdown("### Configure OpenAI on Streamlit Community Cloud")
    st.markdown("""
    1. Open your app dashboard on Streamlit Community Cloud.
    2. Open the app's **Settings** menu.
    3. Find **Secrets**.
    4. Add the following TOML secret, replacing the placeholder with your own API key:

    ```toml
    OPENAI_API_KEY = "your-api-key-here"
    ```

    5. Save the secret and allow the app to restart.

    Keep the key private. Never paste it into `app.py`, commit it to GitHub, or share it in screenshots.
    OpenAI API billing is separate from a ChatGPT subscription.
    """)

    with db() as conn:
        usage = conn.execute("""
            SELECT operation, provider, model, input_tokens, output_tokens,
                   estimated_cost, currency, status, created_at
            FROM ai_usage ORDER BY id DESC LIMIT 100
        """).fetchall()
    st.subheader("Recent AI usage")
    if usage:
        st.dataframe([
            {"Operation": r[0], "Provider": r[1], "Model": r[2],
             "Input tokens": r[3], "Output tokens": r[4],
             "Estimated cost": r[5], "Currency": r[6],
             "Status": r[7], "Date": r[8]}
            for r in usage
        ], use_container_width=True)
        st.caption("Cost is currently recorded as zero unless a pricing calculation is added for the selected model. Token usage is recorded when returned by the provider.")
    else:
        st.info("No AI operations have been recorded yet.")

    st.markdown("### Provider-neutral design")
    st.write("The content-generation provider is isolated in a function. A future release can add other providers without making HPU Core dependent on OpenAI.")


# ============================================================
# ACTIVITY HISTORY
# ============================================================

elif section == "Activity History":
    st.title("HPU Activity History")
    with db() as conn:
        rows = conn.execute("""
            SELECT w.id, p.name, w.item_type, w.title, w.objective,
                   w.recommendation, w.status, w.created_at, w.analysis,
                   w.retrieved_evidence
            FROM work_items w JOIN profiles p ON p.id=w.profile_id
            ORDER BY w.id DESC
        """).fetchall()
    if not rows:
        st.info("No activities have been processed yet.")
    for r in rows:
        with st.expander(f"#{r[0]} · {r[2]} · {r[3]} · {r[1]}"):
            st.write("Profile:", r[1])
            st.write("Status:", r[6])
            st.write("Objective:", r[4])
            st.write("Recommendation:", r[5])
            st.caption(r[7])
            try:
                analysis = json.loads(r[8] or "{}")
                st.write("Signals:", analysis.get("signals", []))
                st.write("Information gaps:", analysis.get("information_gaps", []))
                st.write("Evaluation criteria:", analysis.get("evaluation_criteria", []))
            except Exception:
                st.caption("Stored analysis could not be displayed.")
            try:
                evidence = json.loads(r[9] or "[]")
                if evidence:
                    st.write("Retrieved evidence:")
                    for item in evidence:
                        st.write(f"- {item[1]}: {item[2]}")
            except Exception:
                pass


# ============================================================
# SYSTEM ARCHITECTURE
# ============================================================

elif section == "System Architecture":
    st.title("HPU System Architecture")
    st.markdown("""
    ### 1. Profile Intelligence
    - People, companies, organisations and departments
    - Identity, knowledge, expertise, source records and objectives

    ### 2. HPU Core
    - Profile-context retrieval
    - ID / EGO / SUPER-EGO perspectives
    - Evidence gaps, evaluation criteria and recommendations
    - Activity history and decision records

    ### 3. Optional AI Provider Layer
    - OpenAI text generation
    - Provider and model recorded per operation
    - Local fallback when AI is unavailable
    - Future provider adapters can be added independently

    ### 4. Content and Campaign Operations
    - Content Studio and saved content library
    - Campaign planning
    - Human editorial approval status
    - Performance measurement records

    ### 5. Monitoring and Integrations — next development phase
    - Official social-platform authorisation and APIs
    - Scheduled publishing and permitted interactions
    - Automated analytics ingestion
    - Alerts, listening and competitor monitoring where APIs permit

    ### Important prototype boundaries
    - This release generates drafts; it does not publish to social accounts.
    - It does not automatically monitor live accounts or competitors.
    - Image, audio and full video generation are not yet wired into this release.
    - HPU scoring is a preliminary transparent checklist, not a validated scientific score.
    - Human approval and source verification remain required.
    """)
    st.info("The architecture keeps HPU Core separate from the optional AI provider layer.")
