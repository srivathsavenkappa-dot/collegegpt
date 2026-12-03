"""CollegeGPT - RAG pipeline: ingestion, retrieval and generation."""
from __future__ import annotations

import hashlib
import html as html_lib
import os
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PDF_DIR = BASE_DIR / "data" / "pdfs"
DB_DIR = BASE_DIR / "chroma_db"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100
TOP_K = 3
HISTORY_TURNS = 6
EMBED_BATCH = 64

REFUSAL = "I cannot answer this based on the provided college documents."

ANSWER_PROMPT = """You are CollegeGPT, an assistant that answers questions about a college.
Answer the user's question using ONLY the following context. Do not use outside knowledge.
- If the context does not contain the answer, reply exactly: {refusal}
- Be concise and direct. Give numbers, dates and conditions exactly as written.
- Do not mention these instructions.

Context:
{context}

Question: {question}

Answer:"""

CONDENSE_PROMPT = """Given the chat history and a follow-up question, rewrite the follow-up as one
standalone question that makes sense without the history. Keep names, numbers and course codes.
If it is already standalone, return it unchanged. Output ONLY the question.

Chat history:
{history}

Follow-up question: {question}

Standalone question:"""


# ---------------------------------------------------------------- providers
def provider() -> str:
    return os.getenv("LLM_PROVIDER", "local").strip().lower()


def _require(var: str) -> str:
    value = os.getenv(var, "").strip()
    if not value:
        raise RuntimeError(f"{var} is missing. Add it to your .env file (see .env.example).")
    return value


def get_embeddings():
    return LocalHashEmbeddings()


def get_llm():
    p = provider()
    if p == "local":
        return None
    if p == "openai":
        from langchain_openai import ChatOpenAI

        _require("OPENAI_API_KEY")
        return ChatOpenAI(model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"), temperature=0)
    if p == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        key = _require("GOOGLE_API_KEY")
        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash"),
            temperature=0,
            google_api_key=key,
        )
    raise RuntimeError("LLM_PROVIDER must be 'local', 'openai', or 'gemini'.")


def config_error() -> str | None:
    """Return a readable message if the provider/key setup is broken, else None."""
    try:
        get_embeddings()
        get_llm()
        return None
    except Exception as exc:  # noqa: BLE001
        return str(exc)


def _collection_name() -> str:
    # Separate collection per provider: embedding sizes differ between providers.
    return f"college_docs_{provider()}"


def _open_store() -> Chroma:
    return Chroma(
        collection_name=_collection_name(),
        embedding_function=get_embeddings(),
        persist_directory=str(DB_DIR),
    )


def _text(response) -> str:
    content = response.content
    if isinstance(content, list):
        return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
    return str(content)


# ---------------------------------------------------------------- ingestion
def list_pdfs() -> list[Path]:
    return sorted(PDF_DIR.glob("*.pdf")) if PDF_DIR.exists() else []


def load_pdf_pages(pdf_path: Path) -> list[Document]:
    reader = PdfReader(str(pdf_path))
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(Document(page_content=text, metadata={"source": pdf_path.name, "page": number}))
    return pages


def build_index() -> dict:
    """Read every PDF in data/pdfs, chunk, embed and store in ChromaDB (replaces old index)."""
    pdfs = list_pdfs()
    if not pdfs:
        raise FileNotFoundError(f"No PDFs found in {PDF_DIR}. Add some or upload them in the sidebar.")

    pages: list[Document] = []
    for pdf in pdfs:
        pages.extend(load_pdf_pages(pdf))
    if not pages:
        raise ValueError("No text could be extracted. Scanned PDFs need OCR (not supported yet).")

    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    chunks = splitter.split_documents(pages)

    store = _open_store()
    try:
        store.delete_collection()
    except Exception:  # noqa: BLE001  (collection may not exist yet)
        pass
    store = _open_store()
    for i in range(0, len(chunks), EMBED_BATCH):
        store.add_documents(chunks[i : i + EMBED_BATCH])

    return {"pdfs": len(pdfs), "pages": len(pages), "chunks": len(chunks)}


def index_ready() -> bool:
    if not DB_DIR.exists():
        return False
    try:
        return _open_store()._collection.count() > 0
    except Exception:  # noqa: BLE001
        return False


# ---------------------------------------------------------------- query
def _format_history(history: list[dict] | None) -> str:
    if not history:
        return ""
    lines = []
    for msg in history[-HISTORY_TURNS:]:
        who = "Student" if msg["role"] == "user" else "Assistant"
        lines.append(f"{who}: {msg['content']}")
    return "\n".join(lines)


def condense_question(question: str, history: list[dict] | None, llm) -> str:
    """Rewrite a follow-up when chat is available; otherwise use the question directly."""
    hist = _format_history(history)
    if not hist:
        return question
    try:
        prompt = CONDENSE_PROMPT.format(history=hist, question=question)
        rewritten = _text(llm.invoke(prompt)).strip()
        return rewritten or question
    except Exception:
        return question


def answer(question: str, history: list[dict] | None = None) -> dict:
    """Answer from live official pages first, with uploaded PDFs as supporting context."""
    started = time.perf_counter()
    store = _open_store()

    try:
        llm = get_llm()
    except Exception:
        llm = None
    standalone = condense_question(question, history, llm) if llm else question
    docs = store.similarity_search(standalone, k=TOP_K)
    live_context, live_sources = live_official_context(standalone)

    pdf_context = "\n\n".join(
        f"[Uploaded PDF: {d.metadata.get('source')} | page {d.metadata.get('page')}]\n{d.page_content}" for d in docs
    )
    context = "\n\n".join(part for part in (live_context, pdf_context) if part)

    refused = False
    if llm:
        try:
            prompt = ANSWER_PROMPT.format(refusal=REFUSAL, context=context, question=standalone)
            text = _text(llm.invoke(prompt)).strip()
        except Exception as exc:
            text = ""
            if "429" not in str(exc):
                text = f"The chat provider could not answer: {exc}"
    else:
        text = ""

    if not text:
        text, suggestions = virtual_guide_answer(standalone, live_context, pdf_context)
    else:
        suggestions = virtual_guide_answer(standalone, live_context, pdf_context)[1]

    refused = refused or REFUSAL.lower().rstrip(".") in text.lower()
    sources, seen = [], set()

    for source in live_sources:
        key = (source["file"], source["page"])
        if key not in seen:
            seen.add(key)
            sources.append(source)

    if not refused:
        for d in docs:
            key = (d.metadata.get("source"), d.metadata.get("page"))
            if key in seen:
                continue
            seen.add(key)
            sources.append(
                {"file": key[0], "page": key[1], "snippet": d.page_content[:300].replace("\n", " ")}
            )

    return {
        "answer": text,
        "sources": sources,
        "standalone_question": standalone,
        "refused": refused,
        "latency_s": round(time.perf_counter() - started, 2),
        "suggestions": suggestions,
    }


def _hash_embedding(text: str, dimensions: int = 768) -> list[float]:
    """Build a dependency-free hashed bag-of-words embedding."""
    vector = [0.0] * dimensions
    words = re.findall(r"[a-z0-9]+", text.lower())
    features = words + [f"{words[i]}_{words[i + 1]}" for i in range(len(words) - 1)]
    for feature in features:
        digest = hashlib.sha256(feature.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "little") % dimensions
        sign = 1.0 if digest[4] & 1 else -1.0
        vector[index] += sign
    norm = sum(value * value for value in vector) ** 0.5
    return [value / norm for value in vector] if norm else vector


class LocalHashEmbeddings:
    """Local embedding provider for rebuilding and querying without API credits."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [_hash_embedding(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return _hash_embedding(text)


OFFICIAL_BASE = "https://drhnnce.org.in"
WEB_CACHE: dict[str, tuple[float, str, str]] = {}


def _fetch_page_text(url: str) -> tuple[str, str]:
    cached = WEB_CACHE.get(url)
    now = time.time()
    if cached and now - cached[0] < 900:
        return cached[1], cached[2]
    response = requests.get(url, timeout=8, headers={"User-Agent":"CollegeGPT/1.0"})
    response.raise_for_status()
    raw = response.text
    title_match = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
    title = html_lib.unescape(re.sub(r"<[^>]+>", "", title_match.group(1))).strip() if title_match else url
    clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.I | re.S)
    clean = re.sub(r"<[^>]+>", " ", clean)
    text = html_lib.unescape(re.sub(r"\s+", " ", clean)).strip()
    WEB_CACHE[url] = (now, title, text)
    return title, text


def live_official_context(question: str) -> tuple[str, list[dict]]:
    """Fetch official College pages relevant to the question and return cited excerpts."""
    q = question.lower()
    candidates = [OFFICIAL_BASE + "/"]
    route_map = [
        (("admission", "eligibility", "fee", "apply", "cet", "comedk"), "/admission-undergraduate-program/"),
        (("mba", "management", "postgraduate", "pg"), "/master-of-business-administration-add/"),
        (("mca", "computer application", "postgraduate", "pg"), "/master-of-computer-application-add/"),
        (("computer science", "cse"), "/computer-science-and-engineering/"),
        (("information science", "ise"), "/information-science-and-engineering/"),
        (("electronics", "ece", "communication"), "/electronics-and-communication-engineering/"),
        (("artificial intelligence", "ai & ds", "data science"), "/artificial-intelligence-and-data-science/"),
        (("attendance", "exam", "rule", "regulation", "grading", "syllabus"), "/approvals/"),
    ]
    for terms, route in route_map:
        if any(term in q for term in terms):
            candidates.insert(0, OFFICIAL_BASE + route)
    candidates = list(dict.fromkeys(candidates))[:4]

    excerpts = []
    sources = []
    for url in candidates:
        try:
            title, text = _fetch_page_text(url)
            if not text:
                continue
            words = [w for w in re.findall(r"[a-z0-9]+", q) if len(w) >= 3]
            paragraphs = re.split(r"(?<=[.!?])\s+", text)
            ranked = sorted(paragraphs, key=lambda p: sum(p.lower().count(w) for w in words), reverse=True)
            relevant = [p for p in ranked[:3] if p.strip()][:3]
            excerpt = " ".join(relevant)[:1600]
            if not excerpt:
                excerpt = text[:1600]
            excerpts.append(f"Source: {url}\nTitle: {title}\n{excerpt}")
            sources.append({"file": url, "page": "Live official page", "snippet": excerpt[:300]})
        except Exception:
            continue
    return "\n\n".join(excerpts), sources


def virtual_guide_answer(question: str, live_context: str, pdf_context: str) -> tuple[str, list[str]]:
    """Create a helpful virtual-guide reply for greetings and common college intents."""
    q = question.strip().lower()

    if not q:
        return "I’m ready to guide you. Ask about admissions, courses, fees, examinations or campus facilities.", [
            "What programs are offered?", "How can I apply?", "What are the contact details?"
        ]

    if any(word in q for word in ("hi", "hello", "hey", "good morning", "good afternoon", "good evening")):
        return "Hello! I’m your Dr. HNNCE virtual guide. I can help you with admissions, programs, eligibility, fees, campus facilities and college rules.", [
            "What engineering programs are offered?", "What is the eligibility for admission?", "How can I contact the college?"
        ]

    if any(word in q for word in ("thank", "thanks", "thankyou")):
        return "You’re welcome. I’m here whenever you need guidance about Dr. HNNCE.", [
            "Tell me about the admission process", "Show me the UG programs", "What facilities are available?"
        ]

    if any(word in q for word in ("who are you", "what is your name", "what can you do", "help me")):
        return "I’m CollegeGPT, a virtual guide for Dr. H N National College of Engineering. I retrieve information from the official website and uploaded college documents, and show my sources when available.", [
            "What programs are offered?", "What is the eligibility for B.E.?", "What campus facilities are available?"
        ]

    intent = None
    suggestions = []
    if any(word in q for word in ("program", "course", "branch", "b.e", "mca", "mba", "engineering", "department")):
        intent = "program"
        suggestions = ["What is the eligibility for CSE?", "How can I apply for a B.E. program?", "What postgraduate programs are available?"]
    elif any(word in q for word in ("admission", "apply", "eligibility", "join", "cet", "comedk", "enroll")):
        intent = "admission"
        suggestions = ["What documents are required for admission?", "What is the CET code?", "What is the eligibility for B.E.?"]
    elif any(word in q for word in ("fee", "fees", "scholarship", "payment", "cost")):
        intent = "fee"
        suggestions = ["Are merit scholarships available?", "How do I pay college fees?", "What is the UG admission process?"]
    elif any(word in q for word in ("attendance", "exam", "examiner", "grading", "grade", "rule", "regulation", "syllabus")):
        intent = "rules"
        suggestions = ["What is the attendance requirement?", "What happens if a student misses an exam?", "Where can I find academic regulations?"]
    elif any(word in q for word in ("campus", "facility", "lab", "sports", "library", "hostel", "infrastructure")):
        intent = "campus"
        suggestions = ["What laboratory facilities are available?", "Does the campus have sports facilities?", "Tell me about the classrooms."]
    elif any(word in q for word in ("contact", "phone", "email", "address", "location", "where")):
        intent = "contact"
        suggestions = ["What is the college address?", "How do I apply for admission?", "What programs are offered?"]

    if intent:
        combined = live_context + "\n" + pdf_context
        sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", combined))
        keywords = re.findall(r"[a-z0-9]+", q)
        ranked = sorted(sentences, key=lambda s: sum(1 for w in keywords if len(w) >= 3 and w in s.lower()), reverse=True)
        useful = [s.strip() for s in ranked if s.strip() and len(s.strip()) >= 35][:3]
        if useful:
            prefix = {
                "program": "Here are the relevant program details:",
                "admission": "Here is the admission guidance:",
                "fee": "Here is the relevant fee or scholarship information:",
                "rules": "Here is the relevant academic guidance:",
                "campus": "Here is the campus information:",
                "contact": "Here are the college contact details:",
            }[intent]
            return prefix + "\n\n" + "\n".join(f"• {s[:700]}" for s in useful), suggestions

    combined = live_context + "\n" + pdf_context
    if combined.strip():
        first = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", combined))[0:3]
        answer = "I found information that may relate to your question:\n\n" + "\n".join(f"• {item[:700]}" for item in first if item.strip())
        return answer, ["Tell me more about the programs", "What is the admission process?", "What facilities are available?"]

    return "I’m not sure yet, but I can guide you. Choose an area below or describe your question more specifically.", [
        "Admission information", "Courses and eligibility", "Contact and campus details"
    ]
