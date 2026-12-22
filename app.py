
import streamlit as st
import hashlib
from io import BytesIO
from html import escape, unescape
from html.parser import HTMLParser
from textwrap import dedent

from document_reader import extract_text
from backend.detector import analyze_job, extract_job_details


# ==================================================
# 1. PAGE SETTINGS
# ==================================================

st.set_page_config(
    page_title="JobShield AI",
    page_icon="🛡️",
    layout="wide"
)


# ==================================================
# 2. SESSION STATE
# ==================================================

defaults = {
    "page": "Home",
    "job_file_bytes": None,
    "job_file_name": None,
    "file_signature": None,
    "extracted_text": "",
    "analysis_result": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# 3. HTML CLEANING
# ==================================================

class HTMLTextCleaner(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag.lower() in ("p", "div", "br", "li"):
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag.lower() in ("p", "div", "li"):
            self.parts.append(" ")


def clean_text(value):

    if value is None:
        return ""

    if isinstance(value, (list, tuple, set)):
        return ", ".join(clean_text(x) for x in value)

    value = str(value)
    parser = HTMLTextCleaner()

    try:
        parser.feed(value)
        parser.close()
        value = "".join(parser.parts)
    except Exception:
        pass

    value = unescape(value)

    return " ".join(value.split())


def safe_html(value):
    return escape(clean_text(value))


def render_html(content):
    st.html(dedent(content))


# ==================================================
# 4. CSS DESIGN
# ==================================================

st.markdown("""
<style>

/* MAIN BACKGROUND */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background-color: #FFFFFF !important;
    color: #24212B !important;
}

[data-testid="stMainBlockContainer"] {
    padding-top: 2rem;
}

/* GENERAL TEXT */

.stApp p,
.stApp li,
.stApp label {
    color: #24212B;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background-color: #F3EEFF !important;
}

[data-testid="stSidebar"] * {
    color: #30215F;
}

/* HEADINGS */

h1, h2, h3 {
    color: #3920A5 !important;
}

/* HERO SECTION */

.hero {
    background: linear-gradient(120deg, #F2EDFF, #E9E0FF);
    padding: 30px;
    border-radius: 18px;
    margin-bottom: 25px;
}

.hero h1 {
    color: #3920A5;
    font-size: 34px;
    margin-bottom: 8px;
}

.hero p {
    color: #51466E;
    font-size: 16px;
}

/* FEATURE CARDS */

.feature-card {
    background: #F8F6FF;
    border: 1px solid #E5DDFB;
    border-radius: 14px;
    padding: 20px;
    min-height: 145px;
}

.feature-card h3 {
    font-size: 18px;
    color: #4829A8;
}

.feature-card p {
    font-size: 14px;
    color: #4B465B;
}

/* BUTTONS */

div.stButton > button {
    background-color: #6435D5 !important;
    color: white !important;
    border: 1px solid #6435D5 !important;
    border-radius: 9px !important;
    padding: 10px 22px !important;
    font-weight: 600 !important;
}

div.stButton > button:hover {
    background-color: #4920A8 !important;
    color: white !important;
}

/* FILE UPLOADER */

[data-testid="stFileUploader"] {
    background: #F8F5FF !important;
    border: 1px solid #D8C9FF !important;
    border-radius: 12px !important;
    padding: 14px !important;
}

[data-testid="stFileUploader"] section {
    background: #F8F5FF !important;
    border: 1px dashed #9675E8 !important;
    border-radius: 10px !important;
}

[data-testid="stFileUploader"] button {
    background-color: #6435D5 !important;
    color: white !important;
    border-radius: 8px !important;
}

[data-testid="stFileUploader"] button * {
    color: white !important;
    -webkit-text-fill-color: white !important;
}

[data-testid="stFileUploader"] small,
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] p,
[data-testid="stFileUploader"] span {
    color: #30215F !important;
    opacity: 1 !important;
}

/* UPLOAD STATUS */

.upload-success-status {
    background: #E4F7E9;
    color: #176B35;
    border: 1px solid #A8DDB6;
    border-radius: 9px;
    padding: 11px 13px;
    font-weight: 700;
    margin: 8px 0;
}

.no-file-status {
    background: #F0EAFE;
    color: #3920A5;
    border: 1px solid #D8C9FF;
    border-radius: 9px;
    padding: 11px 13px;
    font-weight: 700;
    margin: 8px 0;
}

/* TEXT AREA */

div[data-testid="stTextArea"] textarea {
    background-color: #FFFFFF !important;
    color: #24212B !important;
    -webkit-text-fill-color: #24212B !important;
    border: 1px solid #C9BCEB !important;
    border-radius: 10px !important;
    font-size: 15px !important;
    line-height: 1.7 !important;
}

div[data-testid="stTextArea"] label {
    color: #3920A5 !important;
    font-weight: 600 !important;
}

/* ALERT MESSAGES - LAVENDER BACKGROUND */

[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stNotificationContentInfo"],
[data-testid="stNotificationContentWarning"] {

    background-color: #E9DDFF !important;
    color: #000000 !important;
    border: 1px solid #C7B2F5 !important;
    border-radius: 10px !important;
}

/* NORMAL BLACK ALERT TEXT */

[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stNotificationContentInfo"] p,
[data-testid="stNotificationContentWarning"] p {

    background-color: #E9DDFF !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    font-weight: 400 !important;
}

/* EXPANDER - WHITE BACKGROUND */

[data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 1px solid #D8CDEE !important;
    border-radius: 10px !important;
}

[data-testid="stExpander"] details,
[data-testid="stExpander"] summary {
    background-color: #FFFFFF !important;
    color: #24212B !important;
}

[data-testid="stExpander"] summary p {
    color: #24212B !important;
}

/* EXTRACTED TEXT AREA */

[data-testid="stExpander"] textarea {
    background-color: #FFFFFF !important;
    color: #24212B !important;
    -webkit-text-fill-color: #24212B !important;
    border: 1px solid #D8CDEE !important;
}

/* FINDING TITLES */

.finding-title {
    background: #6435D5;
    color: white;
    border-radius: 10px;
    padding: 13px 16px;
    margin: 12px 0 8px 0;
    font-weight: 700;
    font-size: 16px;
}

/* FINDING CARDS */

.finding-card {
    background: #FFFFFF;
    color: #24212B;
    border: 1px solid #D8CDEE;
    border-radius: 12px;
    padding: 18px;
    margin-bottom: 16px;
}

.finding-card p {
    color: #24212B;
    margin: 8px 0;
    line-height: 1.6;
}

.finding-card strong {
    color: #30215F;
}

/* WARNING LEVEL COLORS */

.severity-high {
    color: #B42318;
    font-weight: 700;
}

.severity-medium {
    color: #A15C00;
    font-weight: 700;
}

.severity-low {
    color: #725000;
    font-weight: 700;
}

/* METRICS */

[data-testid="stMetricValue"] {
    color: #3920A5 !important;
}

/* LINKS */

.stApp a {
    color: #3920A5 !important;
    font-weight: 600;
}

/* DIVIDERS */

hr {
    border-color: #D8CDEE !important;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 5. HELPER FUNCTIONS
# ==================================================

def change_page(page):
    st.session_state.page = page


def reset_analysis():
    st.session_state.extracted_text = ""
    st.session_state.analysis_result = None


# ==================================================
# 6. EXTRACT JOB DETAILS
# ==================================================

def extract_details_from_text(text):
    return extract_job_details(text)


# ==================================================
# 7. ANALYZE FILE
# ==================================================

def get_analysis():

    if not st.session_state.job_file_bytes:
        return False, "Please upload a file first."

    try:

        file_object = BytesIO(
            st.session_state.job_file_bytes
        )

        file_object.name = st.session_state.job_file_name

        extracted = extract_text(file_object)

        if not extracted or not str(extracted).strip():
            return False, "No readable text was found in this file."

        error_messages = (
            "Document extraction failed:",
            "Image OCR failed:",
            "Unsupported file format.",
            "No readable text found",
            "Video extraction failed:",
        )

        if str(extracted).startswith(error_messages):
            return False, str(extracted)

        extracted = str(extracted)

        st.session_state.extracted_text = extracted

        result = analyze_job(job_text=extracted)

        if not isinstance(result, dict):
            return False, "The detection engine returned an invalid result."

        result["details"] = extract_details_from_text(extracted)

        result.setdefault("emails", [])
        result.setdefault("urls", [])
        result.setdefault("findings", [])

        if not isinstance(result["findings"], list):
            result["findings"] = []

        try:
            score = float(result.get("safety_score", 0))
            score = max(0, min(100, score))
        except (TypeError, ValueError):
            score = 0

        result["safety_score"] = score

        result.setdefault(
            "risk_level",
            "Low Risk" if score >= 75
            else "Medium Risk" if score >= 40
            else "High Risk"
        )

        result.pop("risk_points", None)

        result.setdefault(
            "verification_note",
            "Preliminary automated assessment."
        )

        st.session_state.analysis_result = result

        return True, "Analysis completed successfully."

    except Exception as error:
        return False, f"Analysis failed: {error}"


# ==================================================
# 8. DISPLAY FINDINGS
# ==================================================

def show_findings(findings):

    if not findings:
        st.success("No warning indicators were detected.")
        return

    for item in findings:

        if not isinstance(item, dict):
            continue

        title = safe_html(item.get("title", "Finding"))
        evidence = safe_html(item.get("evidence", "Not available"))
        reason = safe_html(
            item.get("reason", "No explanation available.")
        )

        recommendation = safe_html(
            item.get(
                "recommendation",
                "Verify this information independently."
            )
        )

        severity_raw = clean_text(
            item.get("severity", "Info")
        )

        severity_class = {
            "High": "severity-high",
            "Medium": "severity-medium",
            "Low": "severity-low"
        }.get(severity_raw, "")

        severity = escape(severity_raw)

        render_html(f"""
            <div class="finding-title">
                ⚠️ {title}
            </div>

            <div class="finding-card">

                <p><strong>Evidence:</strong></p>
                <p>{evidence}</p>

                <p><strong>Why this matters:</strong></p>
                <p>{reason}</p>

                <p>
                    <strong>Warning Level:</strong>
                    <span class="{severity_class}">{severity}</span>
                </p>

                <p><strong>Recommendation:</strong></p>
                <p>{recommendation}</p>

            </div>
        """)


# ==================================================
# 9. DISPLAY FOUR JOB DETAILS
# ==================================================

def display_uploaded_details(result):

    details = result.get("details", {})

    if not isinstance(details, dict):
        details = {}

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Company Name**")
        st.write(
            details.get("company", "Not clearly identified")
        )

        st.markdown("**Job Role**")
        st.write(
            details.get("job_role", "Not clearly identified")
        )

    with col2:

        st.markdown("**Salary / Stipend**")
        st.write(
            details.get("salary", "Not clearly identified")
        )

        st.markdown("**Job Location**")
        st.write(
            details.get("location", "Not clearly identified")
        )


# ==================================================
# 10. SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("# 🛡️ JobShield AI")
    st.caption("AI-Powered Job Scam Detection")
    st.divider()

    pages = {
        "🏠 Home": "Home",
        "🛡️ Check Offer": "Check Offer",
        "📊 Safety Score": "Safety Score",
        "ℹ️ About": "About"
    }

    for label, page in pages.items():

        if st.button(
            label,
            use_container_width=True,
            key=f"nav_{page}"
        ):
            change_page(page)
            st.rerun()

    st.divider()

    if st.session_state.job_file_name:

        render_html("""
            <div class="upload-success-status">
                ✓ File uploaded successfully
            </div>
        """)

        st.caption(st.session_state.job_file_name)

    else:

        render_html("""
            <div class="no-file-status">
                No file uploaded yet
            </div>
        """)


# ==================================================
# 11. HOME PAGE
# ==================================================

if st.session_state.page == "Home":

    render_html("""
        <div class="hero">
            <h1>Welcome to JobShield AI 🛡️</h1>
            <p>
                Protect yourself from fake job offers, suspicious recruiters,
                and online employment scams.
            </p>
        </div>
    """)

    st.subheader("Analyze a Job Offer")

    

    uploaded_file = st.file_uploader(
        "Upload your job-related file",
        type=[
            "pdf",
            "docx",
            "txt",
            "png",
            "jpg",
            "jpeg",
            "webp",
            "eml",
            "mp4"
        ],
        key="job_upload"
    )

    if uploaded_file is not None:

        file_bytes = uploaded_file.getvalue()

        signature = hashlib.sha256(
            file_bytes
        ).hexdigest()

        if signature != st.session_state.file_signature:

            st.session_state.file_signature = signature
            st.session_state.job_file_bytes = file_bytes
            st.session_state.job_file_name = uploaded_file.name

            reset_analysis()

        render_html(f"""
            <div class="upload-success-status">
                ✓ Uploaded successfully: {escape(uploaded_file.name)}
            </div>
        """)

        if st.button(
            "Analyze Job Offer",
            use_container_width=True,
            key="analyze_home"
        ):

            with st.spinner(
                "Extracting and analyzing your document..."
            ):

                success, message = get_analysis()

            if success:
                change_page("Check Offer")
                st.rerun()
            else:
                st.error(message)

    elif st.session_state.job_file_name:

        render_html(f"""
            <div class="upload-success-status">
                Previously uploaded:
                {escape(st.session_state.job_file_name)}
            </div>
        """)

        if st.button(
            "Analyze Uploaded File",
            key="analyze_saved"
        ):

            with st.spinner("Analyzing your file..."):

                success, message = get_analysis()

            if success:
                change_page("Check Offer")
                st.rerun()
            else:
                st.error(message)

    st.divider()

    st.subheader("What JobShield AI checks")

    col1, col2, col3 = st.columns(3)

    with col1:

        render_html("""
            <div class="feature-card">
                <h3>📄 Document Analysis</h3>
                <p>
                    Extracts job details and identifies suspicious
                    phrases in uploaded content.
                </p>
            </div>
        """)

    with col2:

        render_html("""
            <div class="feature-card">
                <h3>🔍 Scam Detection</h3>
                <p>
                    Checks suspicious recruitment claims, email
                    patterns and website links internally.
                </p>
            </div>
        """)

    with col3:

        render_html("""
            <div class="feature-card">
                <h3>📊 Safety Score</h3>
                <p>
                    Calculates a preliminary safety score
                    with explanations.
                </p>
            </div>
        """)


# ==================================================
# 12. CHECK OFFER PAGE
# ==================================================

elif st.session_state.page == "Check Offer":

    st.title("🛡️ Job Offer Analysis")

    st.write(
        "Review the extracted document details and detected warnings."
    )

    if not st.session_state.job_file_bytes:

        st.warning("Please upload a file on the Home page first.")

        if st.button("Go to Home", key="check_go_home"):
            change_page("Home")
            st.rerun()

    else:

        st.info(
            f"Current file: {st.session_state.job_file_name}"
        )

        if st.session_state.analysis_result is None:

            if st.button(
                "Analyze Uploaded File",
                key="analyze_check"
            ):

                with st.spinner("Analyzing your uploaded file..."):

                    success, message = get_analysis()

                if success:
                    st.rerun()
                else:
                    st.error(message)

        if st.session_state.extracted_text:

            with st.expander(
                "View Extracted Document Text",
                expanded=True
            ):

                st.text_area(
                    "Extracted content",
                    value=st.session_state.extracted_text,
                    height=250,
                    disabled=True,
                    key="extracted_content"
                )

        result = st.session_state.analysis_result

        if result:

            st.divider()

            st.subheader("Extracted Job Details")

            display_uploaded_details(result)

            st.divider()

            st.subheader("Detected Warnings")

            show_findings(
                result.get("findings", [])
            )


# ==================================================
# 13. SAFETY SCORE PAGE
# ==================================================

elif st.session_state.page == "Safety Score":

    st.title("📊 Job Safety Score")

    result = st.session_state.analysis_result

    if not result:

        st.warning("Upload and analyze a file first.")

    else:

        score = float(
            result.get("safety_score", 0)
        )

        risk = clean_text(
            result.get("risk_level", "Not available")
        )

        st.subheader("Overall Safety Assessment")

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Safety Score",
                f"{score:g}/100"
            )

        with col2:
            st.metric(
                "Risk Level",
                risk
            )

        st.progress(
            max(0.0, min(1.0, score / 100))
        )

        st.divider()

        st.subheader("Evidence Behind the Score")

        show_findings(
            result.get("findings", [])
        )


# ==================================================
# 14. ABOUT PAGE
# ==================================================

elif st.session_state.page == "About":

    st.title("ℹ️ About JobShield AI")

    st.write("""
    JobShield AI is a job scam detection and preliminary verification
    system designed to help users identify suspicious job offers.
    """)

    st.subheader("Main Features")

    st.write("""
    - Job offer document analysis
    - PDF, DOCX, TXT, image, and email extraction
    - MP4 video text extraction (if supported by the document reader)
    - Suspicious phrase detection
    - Recruiter email pattern checks
    - Suspicious website URL checks
    - Job safety score calculation
    - Evidence-based warnings
    - Detailed safety recommendations
    """)

    st.divider()
