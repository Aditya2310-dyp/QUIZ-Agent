# ================== quiz_backend.py ==================
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END
from typing import TypedDict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings
import sqlite3
import random
import re
import os

# ================== LLM ==================
llm = ChatOllama(model="llama3")

# ================== DATABASE ==================
DB_PATH = "quiz.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            question TEXT,
            user_answer TEXT,
            correct_answer TEXT,
            difficulty TEXT,
            correct INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn, cursor

# ================== PDF LOADING ==================
_vectorstore_cache = {}

def load_pdf(pdf_path: str):
    if pdf_path in _vectorstore_cache:
        return _vectorstore_cache[pdf_path]

    loader = PyPDFLoader(pdf_path)
    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)
    docs = splitter.split_documents(documents)

    embeddings = OllamaEmbeddings(model="llama3")
    vectorstore = Chroma.from_documents(docs, embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 10})

    _vectorstore_cache[pdf_path] = (retriever, len(documents))
    return retriever, len(documents)

# ================== STATE ==================
class PdfState(TypedDict):
    question: str
    answer: str
    user_answer: str
    difficulty: str
    score: int
    total: int
    used_contexts: list
    session_id: str
    pdf_path: str

# ================== CORE FUNCTIONS ==================

def generate_question_for_state(state: dict) -> dict:
    difficulty = state["difficulty"]
    used = state.get("used_contexts", [])
    pdf_path = state["pdf_path"]

    retriever, _ = load_pdf(pdf_path)
    all_docs = retriever.invoke("concept definition method result")
    unused_docs = [d for d in all_docs if d.page_content not in used]

    if not unused_docs:
        unused_docs = all_docs

    chosen = random.choice(unused_docs)
    context = chosen.page_content
    used.append(context)

    prompt = f"""You are a quiz generator. Read the content below and create ONE {difficulty} question.

Content:
{context}

Rules:
- Output ONLY two lines, no extra text, no intro, no explanation
- Line 1 must start with exactly "Q: "
- Line 2 must start with exactly "A: "

Example output:
Q: What is the capital of France?
A: Paris

Now generate:"""

    response = llm.invoke(prompt)
    text = response.content.strip()

    question = ""
    answer = ""
    for line in text.splitlines():
        line = line.strip()
        if line.lower().startswith("q:") and not question:
            question = line[2:].strip()
        elif line.lower().startswith("a:") and not answer:
            answer = line[2:].strip()

    if not question or not answer:
        if "A:" in text:
            parts = text.split("A:", 1)
            question = parts[0].replace("Q:", "").strip()
            answer = parts[1].strip()
        else:
            question = "What is the main topic of this document?"
            answer = "See the document for details."

    return {
        **state,
        "question": question,
        "answer": answer,
        "user_answer": "",
        "used_contexts": used,
    }

def evaluate_answer(question: str, correct_answer: str, user_answer: str) -> bool:
    stripped = user_answer.strip()

    # ── Layer 1: Hard sanity checks ──
    if len(stripped) < 3:
        return False

    alpha_chars = re.sub(r'[^a-zA-Z]', '', stripped)
    if len(alpha_chars) < 2:
        return False

    # ── Layer 2: Strict LLM check ──
    prompt = f"""You are a strict quiz evaluator. Your job is to decide if the user's answer is correct.
"""
    response = llm.invoke(prompt)
    verdict = response.content.strip().lower()
    return verdict == "yes" or verdict.startswith("yes\n")



def save_result_to_db(session_id: str, question: str, user_answer: str,
                       correct_answer: str, difficulty: str, correct: bool):
    conn, cursor = get_db()
    cursor.execute(
        """INSERT INTO results
           (session_id, question, user_answer, correct_answer, difficulty, correct)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (session_id, question, user_answer, correct_answer, difficulty, int(correct))
    )
    conn.commit()
    conn.close()


def decide_difficulty(score: int, total: int) -> str:
    if total == 0:
        return "easy"
    accuracy = score / total
    if accuracy > 0.7:
        return "hard"
    elif accuracy < 0.4:
        return "easy"
    else:
        return "medium"


def get_session_stats(session_id: str) -> dict:
    conn, cursor = get_db()
    cursor.execute("SELECT COUNT(*) as total FROM results WHERE session_id=?", (session_id,))
    total = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) as correct FROM results WHERE session_id=? AND correct=1", (session_id,))
    correct = cursor.fetchone()["correct"]
    conn.close()
    return {"total": total, "correct": correct}


def get_all_history(session_id: str) -> list:
    conn, cursor = get_db()
    cursor.execute("""
        SELECT question, user_answer, correct_answer, difficulty, correct, timestamp
        FROM results WHERE session_id=? ORDER BY timestamp DESC
    """, (session_id,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows