# ================== app.py ==================
# Run with: streamlit run app.py

import streamlit as st
import uuid
import os
from main import (
    load_pdf,
    generate_question_for_state,
    evaluate_answer,
    save_result_to_db,
    decide_difficulty,
    get_session_stats,
    get_all_history,
)

# ─────────────────────────────────────────────
#  PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="QuizMind — PDF Quiz Engine",
    page_icon="🧠",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  CUSTOM CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&display=swap');

:root {
    --bg:       #0d0f12;
    --surface:  #14171c;
    --border:   #1f2430;
    --accent:   #e8ff47;
    --accent2:  #47c8ff;
    --danger:   #ff5c5c;
    --text:     #e6eaf0;
    --muted:    #6b7280;
    --easy:     #4ade80;
    --medium:   #facc15;
    --hard:     #f97316;
}

html, body, [class*="css"] {
    font-family: 'DM Mono', monospace !important;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 2rem !important; max-width: 760px !important; }

h1, h2, h3 {
    font-family: 'Syne', sans-serif !important;
    letter-spacing: -0.02em;
}

.quiz-title {
    font-family: 'Syne', sans-serif;
    font-size: 2.6rem;
    font-weight: 800;
    color: var(--accent);
    letter-spacing: -0.03em;
    line-height: 1;
    margin-bottom: 0.2rem;
}
.quiz-subtitle {
    font-family: 'DM Mono', monospace;
    font-size: 0.78rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.12em;
    margin-bottom: 2rem;
}

.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1.2rem;
}
.card-accent { border-left: 3px solid var(--accent); }

.question-label {
    font-size: 0.68rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.14em;
    margin-bottom: 0.5rem;
}
.question-text {
    font-family: 'Syne', sans-serif;
    font-size: 1.25rem;
    font-weight: 600;
    color: var(--text);
    line-height: 1.45;
}

.prog-track {
    background: var(--border);
    border-radius: 99px;
    height: 6px;
    margin: 0.8rem 0;
    overflow: hidden;
}
.prog-fill {
    background: var(--accent);
    height: 100%;
    border-radius: 99px;
    transition: width 0.4s ease;
}

.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 99px;
    font-size: 0.7rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}
.badge-easy   { background: #14291e; color: var(--easy);   border: 1px solid var(--easy); }
.badge-medium { background: #2a2310; color: var(--medium); border: 1px solid var(--medium); }
.badge-hard   { background: #2a1710; color: var(--hard);   border: 1px solid var(--hard); }

.result-correct {
    background: #0d2218;
    border: 1px solid #1a4d2e;
    border-left: 3px solid var(--easy);
    border-radius: 8px;
    padding: 1rem 1.2rem;
    margin-top: 0.8rem;
}
.result-wrong {
    background: #220d0d;
    border: 1px solid #4d1a1a;
    border-left: 3px solid var(--danger);
    border-radius: 8px;
    padding: 1rem 1.2rem;
    margin-top: 0.8rem;
}

.stTextInput > label { display: none !important; }

div[data-testid="stTextInput"] input {
    background: #1a1e26 !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'DM Mono', monospace !important;
    font-size: 0.92rem !important;
    padding: 0.65rem 1rem !important;
    transition: border-color 0.2s;
}
div[data-testid="stTextInput"] input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(232,255,71,0.12) !important;
}

div[data-testid="stButton"] button {
    background: var(--accent) !important;
    color: #0d0f12 !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.88rem !important;
    letter-spacing: 0.04em !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.55rem 1.4rem !important;
    transition: opacity 0.15s !important;
    width: 100% !important;
}
div[data-testid="stButton"] button:hover { opacity: 0.85 !important; }

div[data-testid="stFileUploader"] {
    background: var(--surface) !important;
    border: 1px dashed var(--border) !important;
    border-radius: 10px !important;
}

section[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] .stMarkdown h3 {
    color: var(--accent) !important;
    font-size: 0.85rem !important;
    text-transform: uppercase;
    letter-spacing: 0.1em;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  SESSION STATE INIT
# ─────────────────────────────────────────────
def init_session():
    defaults = {
        "session_id":     str(uuid.uuid4()),
        "phase":          "upload",
        "pdf_path":       None,
        "question":       "",
        "answer":         "",
        "user_answer":    "",
        "difficulty":     "easy",
        "score":          0,
        "total":          0,
        "used_contexts":  [],
        "last_correct":   None,
        "max_questions":  5,
        "feedback_shown": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()
ss = st.session_state

# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🧠 QuizMind")
    st.markdown("---")

    if ss.phase != "upload":
        acc = (ss.score / ss.total * 100) if ss.total > 0 else 0

        st.markdown(f"""
        <div style='font-size:0.75rem; color:#6b7280; text-transform:uppercase;
                    letter-spacing:0.1em; margin-bottom:0.8rem;'>Current Session</div>
        <div style='font-size:2rem; font-family:Syne,sans-serif; font-weight:800;
                    color:#e8ff47; line-height:1;'>
            {ss.score}<span style='font-size:1rem; color:#6b7280;'>/{ss.total}</span>
        </div>
        <div style='font-size:0.8rem; color:#6b7280; margin-top:0.2rem;'>
            {acc:.0f}% accuracy
        </div>
        <div style='margin-top:0.8rem;'>
            <span class='badge badge-{ss.difficulty}'>{ss.difficulty}</span>
        </div>
        """, unsafe_allow_html=True)

        pct = int((ss.total / ss.max_questions) * 100)
        st.markdown(f"""
        <div class='prog-track' style='margin-top:1rem;'>
            <div class='prog-fill' style='width:{pct}%;'></div>
        </div>
        <div style='font-size:0.7rem; color:#6b7280;'>
            Question {ss.total + 1} of {ss.max_questions}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

    st.markdown("### ⚙️ Settings")
    ss.max_questions = st.slider("Questions per session", 3, 15, ss.max_questions)

    if ss.phase != "upload":
        st.markdown("---")
        if st.button("🔄 Restart Quiz"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

# ─────────────────────────────────────────────
#  HEADER
# ─────────────────────────────────────────────
st.markdown("""
<div class='quiz-title'>QuizMind</div>
<div class='quiz-subtitle'>PDF-Powered Adaptive Quiz Engine</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  PHASE 1 — UPLOAD
# ─────────────────────────────────────────────
if ss.phase == "upload":
    st.markdown("""
    <div class='card card-accent'>
        <div style='font-size:0.75rem; color:#6b7280; text-transform:uppercase;
                    letter-spacing:0.1em; margin-bottom:0.6rem;'>Step 1</div>
        <div style='font-family:Syne,sans-serif; font-size:1.1rem; font-weight:700;
                    margin-bottom:0.4rem;'>Upload your PDF</div>
        <div style='font-size:0.82rem; color:#6b7280; line-height:1.6;'>
            The engine will embed your document, then generate adaptive questions
            based on what you know — getting harder as you improve.
        </div>
    </div>
    """, unsafe_allow_html=True)

    uploaded = st.file_uploader("Upload PDF", type=["pdf"], label_visibility="collapsed")


    if uploaded:
        # CORRECT
        import tempfile

        tmp_path = os.path.join(tempfile.gettempdir(), uploaded.name)
        with open(tmp_path, "wb") as f:
            f.write(uploaded.read())

        with st.spinner("📚 Embedding document — this takes ~30s on first load…"):
            try:
                retriever, pages = load_pdf(tmp_path)
                ss.pdf_path = tmp_path
                st.success(f"✅ Loaded **{pages}** pages from `{uploaded.name}`")
            except Exception as e:
                st.error(f"❌ Failed to load PDF: {e}")

        if ss.pdf_path:
            if st.button("Start Quiz →"):
                with st.spinner("Generating first question…"):
                    new_state = generate_question_for_state({
                        "difficulty":    ss.difficulty,
                        "used_contexts": ss.used_contexts,
                        "pdf_path":      ss.pdf_path,
                        "score":         0,
                        "total":         0,
                    })
                ss.question      = new_state["question"]
                ss.answer        = new_state["answer"]
                ss.used_contexts = new_state["used_contexts"]
                ss.phase         = "quiz"
                st.rerun()


# ─────────────────────────────────────────────
#  PHASE 2 — QUIZ
# ─────────────────────────────────────────────
elif ss.phase == "quiz":

    st.markdown(f"""
    <div class='card card-accent'>
        <div style='display:flex; justify-content:space-between; align-items:center;
                    margin-bottom:0.8rem;'>
            <div class='question-label'>Question {ss.total + 1} / {ss.max_questions}</div>
            <span class='badge badge-{ss.difficulty}'>{ss.difficulty}</span>
        </div>
        <div class='question-text'>{ss.question}</div>
    </div>
    """, unsafe_allow_html=True)

    if not ss.feedback_shown:
        user_input = st.text_input(
            "Your answer",
            key="answer_input",
            placeholder="Type your answer here…"
        )

        if st.button("Submit Answer"):
            if not user_input.strip():
                st.warning("Please type an answer first.")
            else:
                ss.user_answer = user_input.strip()

                with st.spinner("Evaluating…"):
                    correct = evaluate_answer(ss.question, ss.answer, ss.user_answer)

                ss.last_correct = correct
                if correct:
                    ss.score += 1
                ss.total += 1

                save_result_to_db(
                    session_id=ss.session_id,
                    question=ss.question,
                    user_answer=ss.user_answer,
                    correct_answer=ss.answer,
                    difficulty=ss.difficulty,
                    correct=correct,
                )

                ss.feedback_shown = True
                st.rerun()

    if ss.feedback_shown:
        if ss.last_correct:
            st.markdown(f"""
            <div class='result-correct'>
                <div style='font-weight:600; color:#4ade80; margin-bottom:0.3rem;'>
                    ✅ Correct!
                </div>
                <div style='font-size:0.82rem; color:#a0b0a8;'>
                    <b>Your answer:</b> {ss.user_answer}
                </div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class='result-wrong'>
                <div style='font-weight:600; color:#ff5c5c; margin-bottom:0.3rem;'>
                    ❌ Not quite.
                </div>
                <div style='font-size:0.82rem; color:#b0a0a0; margin-bottom:0.25rem;'>
                    <b>Your answer:</b> {ss.user_answer}
                </div>
                <div style='font-size:0.82rem; color:#c8e0d0;'>
                    <b>Correct answer:</b> {ss.answer}
                </div>
            </div>
            """, unsafe_allow_html=True)

        is_last = ss.total >= ss.max_questions
        btn_label = "View Results →" if is_last else "Next Question →"

        if st.button(btn_label):
            if is_last:
                ss.phase = "result"
                st.rerun()
            else:
                ss.difficulty = decide_difficulty(ss.score, ss.total)
                with st.spinner("Generating next question…"):
                    new_state = generate_question_for_state({
                        "difficulty":    ss.difficulty,
                        "used_contexts": ss.used_contexts,
                        "pdf_path":      ss.pdf_path,
                        "score":         ss.score,
                        "total":         ss.total,
                    })
                ss.question       = new_state["question"]
                ss.answer         = new_state["answer"]
                ss.used_contexts  = new_state["used_contexts"]
                ss.feedback_shown = False
                ss.last_correct   = None
                st.rerun()


# ─────────────────────────────────────────────
#  PHASE 3 — RESULTS
# ─────────────────────────────────────────────
elif ss.phase == "result":
    acc = (ss.score / ss.total * 100) if ss.total > 0 else 0

    if acc >= 80:
        grade, grade_color, grade_msg = "A", "#4ade80", "Outstanding performance!"
    elif acc >= 60:
        grade, grade_color, grade_msg = "B", "#e8ff47", "Good job — keep it up."
    elif acc >= 40:
        grade, grade_color, grade_msg = "C", "#facc15", "Room to grow — review the material."
    else:
        grade, grade_color, grade_msg = "D", "#ff5c5c", "Try again after reviewing the PDF."

    st.markdown(f"""
    <div class='card' style='text-align:center; padding: 2rem;'>
        <div style='font-size:0.72rem; color:#6b7280; text-transform:uppercase;
                    letter-spacing:0.14em; margin-bottom:0.6rem;'>Session Complete</div>
        <div style='font-family:Syne,sans-serif; font-size:4.5rem; font-weight:800;
                    color:{grade_color}; line-height:1; margin-bottom:0.2rem;'>
            {grade}
        </div>
        <div style='font-size:2rem; font-family:Syne,sans-serif; font-weight:700;
                    color:#e6eaf0;'>
            {ss.score} <span style='color:#6b7280; font-size:1.2rem;'>/ {ss.total}</span>
        </div>
        <div style='font-size:1rem; color:#6b7280; margin-top:0.2rem;'>
            {acc:.0f}% accuracy
        </div>
        <div style='font-size:0.85rem; color:{grade_color}; margin-top:0.8rem;
                    font-family:Syne,sans-serif;'>
            {grade_msg}
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='margin-top:1.5rem;'></div>", unsafe_allow_html=True)
    st.markdown("#### Review")

    history = get_all_history(ss.session_id)
    if history:
        for i, row in enumerate(history, 1):
            icon = "✅" if row["correct"] else "❌"
            correct_block = "" if row["correct"] else f"<div style='font-size:0.78rem; color:#4ade80; margin-top:0.15rem;'>Correct: <span>{row['correct_answer']}</span></div>"
            st.markdown(f"""
            <div class='card' style='padding:1rem 1.2rem; margin-bottom:0.6rem;'>
                <div style='display:flex; justify-content:space-between;
                            align-items:flex-start; gap:0.5rem;'>
                    <div style='font-size:0.8rem; color:#6b7280;'>Q{i}</div>
                    <div style='display:flex; gap:0.4rem; align-items:center;'>
                        <span class='badge badge-{row["difficulty"]}'>{row['difficulty']}</span>
                        <span style='font-size:0.85rem;'>{icon}</span>
                    </div>
                </div>
                <div style='font-size:0.92rem; font-family:Syne,sans-serif;
                            font-weight:600; margin: 0.4rem 0 0.3rem;'>
                    {row['question']}
                </div>
                <div style='font-size:0.78rem; color:#6b7280;'>
                    Your answer: <span style='color:#e6eaf0;'>{row['user_answer']}</span>
                </div>
                {correct_block}
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='margin-top:0.5rem;'></div>", unsafe_allow_html=True)
    if st.button("🔄 Start New Session"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
