"""ForgeAI Streamlit UI – build, evaluate, and chat with document-grounded agents."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st
from engine.runner import AgentRunner

ROOT      = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "artifacts"

# Sync Streamlit Cloud secrets into os.environ so LLMClient can read them
try:
    for _k in ("LLM_PROVIDER", "GROQ_API_KEY", "GROQ_MODEL", "OLLAMA_BASE_URL", "OLLAMA_MODEL"):
        if _k in st.secrets and not os.getenv(_k):
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass

# ── page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ForgeAI Factory",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── base ── */
:root {
  --ocean:  #0b2d3d;
  --teal:   #157a87;
  --teal2:  #1aa8b8;
  --foam:   #d8f0ee;
  --coral:  #f07a5a;
  --light:  #f0f6f5;
  --white:  #ffffff;
  --text:   #0f2d38;
  --muted:  #5a7a84;
  --border: #c4deda;
}
html, body, .stApp { background: var(--light) !important; }

/* ── sidebar ── */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0b2d3d 0%, #0d3f52 100%) !important;
  border-right: 1px solid #1a4a5e;
}
[data-testid="stSidebar"] * { color: #c8e8e4 !important; }
[data-testid="stSidebar"] .stRadio label span { color: #e8f8f6 !important; font-size:.95rem; }
[data-testid="stSidebar"] .stRadio [data-testid="stMarkdownContainer"] p {
  color: #aed6d0 !important; font-size:.82rem;
}

/* ── hero ── */
.hero {
  background: linear-gradient(135deg, #0b2d3d 0%, #157a87 60%, #1aa8b8 100%);
  border-radius: 20px;
  padding: 2rem 2.4rem 1.8rem;
  margin-bottom: 1.6rem;
  position: relative;
  overflow: hidden;
}
.hero::after {
  content: "";
  position: absolute; top: -40px; right: -40px;
  width: 180px; height: 180px;
  border-radius: 50%;
  background: rgba(255,255,255,.06);
}
.hero h1 { margin: 0 0 .4rem; color: #fff; font-size: 2rem; font-weight: 700; }
.hero p  { margin: 0; color: #b8e8e2; font-size: 1rem; }
.hero .badge {
  display: inline-block;
  background: rgba(255,255,255,.18);
  color: #fff;
  border-radius: 20px;
  padding: 3px 12px;
  font-size: .78rem;
  margin-top: .7rem;
  margin-right: 4px;
  backdrop-filter: blur(4px);
}

/* ── cards ── */
.card {
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 1.3rem 1.5rem;
  color: var(--text);
}
.card h3 { margin: 0 0 .7rem; color: var(--ocean); font-size: 1rem; }
.card ul { margin: 0; padding-left: 1.2rem; }
.card li  { margin-bottom: .35rem; font-size: .92rem; color: #2a5060; }

/* ── agent card ── */
.agent-card {
  background: var(--white);
  border: 1.5px solid var(--border);
  border-left: 5px solid var(--teal);
  border-radius: 14px;
  padding: 1.1rem 1.4rem;
  margin-bottom: 1.2rem;
  color: var(--text);
}
.agent-card strong { color: var(--ocean) !important; }
.agent-card code {
  background: #e3f4f1 !important;
  color: #0b2d3d !important;
  padding: 2px 7px;
  border-radius: 6px;
  font-size: .82rem;
}
.agent-card .name { font-size: 1.05rem; font-weight: 700; color: var(--ocean); }
.agent-card .docs { font-size: .82rem; color: var(--muted); margin: .3rem 0 .7rem; }

/* ── ensure widget labels, progress, and spinner text stay legible ── */
[data-testid="stWidgetLabel"] label,
[data-testid="stWidgetLabel"] p,
[data-testid="stCheckbox"] label p,
[data-testid="stProgress"] p,
[data-testid="stSpinner"] p,
[data-testid="stSpinner"] div,
section[data-testid="stMain"] .stAlert p {
  color: var(--ocean) !important;
  font-weight: 600 !important;
}
.tag {
  display: inline-block; border-radius: 20px;
  padding: 2px 10px; font-size: .78rem; margin: 2px; font-weight: 500;
}
.tag-green { background: #e0f5ef; color: #1a7a5a; }
.tag-red   { background: #fdecea; color: #c0392b; }

/* ── chat bubbles ── */
.bubble-user {
  background: linear-gradient(135deg, #157a87, #1aa8b8);
  color: white;
  border-radius: 18px 18px 4px 18px;
  padding: .9rem 1.2rem;
  margin: .6rem 0;
  max-width: 80%;
  margin-left: auto;
  font-size: .95rem;
  line-height: 1.6;
  box-shadow: 0 2px 8px rgba(21,122,135,.25);
}
.bubble-ai {
  background: white;
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 18px 18px 18px 4px;
  padding: .9rem 1.2rem;
  margin: .6rem 0;
  max-width: 85%;
  font-size: .95rem;
  line-height: 1.6;
  box-shadow: 0 2px 8px rgba(0,0,0,.06);
}
.bubble-refuse {
  background: #fff8f7;
  color: #5c1f16;
  border: 1px solid #f5c6be;
  border-radius: 18px 18px 18px 4px;
  padding: .9rem 1.2rem;
  margin: .6rem 0;
  max-width: 85%;
  font-size: .95rem;
  line-height: 1.6;
}
.bubble-time { font-size: .72rem; color: var(--muted); margin-top: .2rem; }
.source-pill {
  display: inline-block;
  background: #e3f4f1; color: #157a87;
  border-radius: 20px; padding: 2px 10px;
  font-size: .76rem; margin: 3px 3px 0 0; font-weight: 500;
}

/* ── example chips ── */
.stButton > button {
  border-radius: 24px !important;
  border: 1.5px solid var(--border) !important;
  background: white !important;
  color: var(--ocean) !important;
  font-size: .84rem !important;
  padding: .4rem .9rem !important;
  transition: all .15s;
}
.stButton > button:hover {
  border-color: var(--teal) !important;
  color: var(--teal) !important;
  background: #f0faf9 !important;
}

/* ── primary button ── */
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #157a87, #1aa8b8) !important;
  border: none !important; color: white !important;
  border-radius: 10px !important; font-weight: 600 !important;
  font-size: 1rem !important; padding: .6rem 1.2rem !important;
  box-shadow: 0 4px 14px rgba(21,122,135,.3) !important;
  transition: all .2s;
}
.stButton > button[kind="primary"]:hover {
  box-shadow: 0 6px 20px rgba(21,122,135,.45) !important;
  transform: translateY(-1px);
}

/* ── metrics ── */
div[data-testid="stMetric"] {
  background: white !important; border: 1px solid var(--border) !important;
  border-radius: 14px !important; padding: 1rem 1.2rem !important;
}
div[data-testid="stMetric"] label { color: var(--muted) !important; font-size: .82rem !important; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
  color: var(--ocean) !important; font-size: 1.5rem !important; font-weight: 700 !important;
}

/* ── divider ── */
hr { border-color: var(--border) !important; }

/* ── selectbox ── */
div[data-baseweb="select"] > div {
  border-radius: 10px !important; border-color: var(--border) !important;
}

/* ── scrollable chat container ── */
.chat-scroll {
  max-height: 60vh; overflow-y: auto;
  padding: 0 .5rem;
  scrollbar-width: thin;
  scrollbar-color: var(--border) transparent;
}
</style>
""", unsafe_allow_html=True)


# ── helpers ───────────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def load_agent(path: str, mtime: float) -> AgentRunner:
    del mtime
    return AgentRunner(path)


def find_agents() -> list[Path]:
    valid: list[Path] = []
    for p in ARTIFACTS.rglob("agent_definition*.json"):
        if not p.is_file():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if data.get("documents"):
                valid.append(p.resolve())
        except Exception:
            continue
    return sorted(valid, key=lambda p: p.stat().st_mtime, reverse=True)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def friendly_label(path: Path) -> str:
    try:
        name = read_json(path).get("name", "").strip() or "Agent"
    except Exception:
        name = "Agent"
    folder = path.parent.name
    dt = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %b %Y %H:%M")
    return f"{name}  ·  {folder}  ·  {dt}"


def now_str() -> str:
    return datetime.now().strftime("%H:%M")


def model_label() -> str:
    p = os.getenv("LLM_PROVIDER", "ollama")
    return f"Groq · {os.getenv('GROQ_MODEL','?')}" if p == "groq" \
        else f"Ollama · {os.getenv('OLLAMA_MODEL','?')}"


def is_refusal(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in ["cannot answer", "i cannot", "not covered", "outside the scope"])


def suggest_examples(agent_path: Path, defn: dict[str, Any]) -> list[str]:
    """Build 6 tailored example questions for the currently selected agent."""
    name = defn.get("name", "").lower()
    docs_text = " ".join(defn.get("documents", [])).lower()
    req = defn.get("requirements_snapshot", {})
    in_scope = req.get("scope", {}).get("in_scope", [])
    topics = req.get("must_answer_topics", [])
    combined = f"{name} {docs_text} {' '.join(in_scope)}".lower()

    if any(k in combined for k in ["spare", "catalog", "supplier", "lead-time", "lead time", "stock"]):
        return [
            "What is the stock and unit price of Marine fuel filter?",
            "Who supplies the Impeller pump kit and what is its price?",
            "What is the lead time for Harbor Supply?",
            "Which spares are supplied by Bluewater Parts?",
            "What is the total cost for 5 units of Stainless hose clamp 50mm?",
            "What supplier terms apply to urgent orders?",
        ]

    if any(k in combined for k in ["leave", "attendance", "hr_", "shore staff"]):
        return [
            "How many annual leave days am I entitled to?",
            "What is the late arrival policy?",
            "Can I carry forward unused leave to next year?",
            "How do I correct a wrong attendance record?",
            "What are the standard working hours?",
            "When is a medical certificate required?",
        ]

    # Dynamic fallback for any newly built custom agent
    suggestions: list[str] = []
    for t in topics:
        clean = t.lstrip("0123456789. ").strip()
        if clean:
            suggestions.append(f"What do the documents say about {clean}?")
        if len(suggestions) >= 6:
            return suggestions

    eval_path = agent_path.parent / "eval_set.json"
    if eval_path.exists():
        try:
            cases = read_json(eval_path).get("cases", [])
            for c in cases:
                if c.get("type") in {"answerable", "multi_fact"}:
                    q = c.get("question", "").strip()
                    if q and "___" not in q:
                        suggestions.append(q)
                if len(suggestions) >= 6:
                    return suggestions
        except Exception:
            pass

    for item in in_scope:
        suggestions.append(f"Explain the policy or details for {item}.")
        if len(suggestions) >= 6:
            return suggestions

    return suggestions or [
        "Summarize the key information in the attached documents.",
        "What topics are covered by these documents?",
        "What are the main rules or requirements listed?",
    ]


# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🌊 ForgeAI")
    st.caption("Build, evaluate, and use document-grounded agents.")
    st.divider()
    page = st.radio(
        "nav", ["🔨  Build an agent", "💬  Chat with an agent"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown(f"**🤖 Model**\n\n`{model_label()}`")
    st.divider()
    st.caption("Artifacts → `artifacts/`\nModel calls happen on run or message.")


# ══════════════════════════════════════════════════════════════════════════════
#  BUILD PAGE
# ══════════════════════════════════════════════════════════════════════════════
if page == "🔨  Build an agent":

    st.markdown("""
    <div class="hero">
      <h1>🔨 Build an agent</h1>
      <p>Describe what your agent should do, upload its source documents,<br>
         and ForgeAI will build, evaluate, and score it automatically.</p>
      <span class="badge">📋 Requirements</span>
      <span class="badge">🤖 Agent definition</span>
      <span class="badge">🧪 Eval set</span>
      <span class="badge">📊 Scorecard</span>
      <span class="badge">📄 Final report</span>
    </div>
    """, unsafe_allow_html=True)

    left, right = st.columns([1.35, 0.65], gap="large")

    with left:
        brief = st.text_area(
            "What should the agent do?",
            placeholder=(
                "e.g. Answer leave and attendance questions for shore staff. "
                "Cite the relevant policy section and refuse unsupported HR topics."
            ),
            height=170,
        )

        uploads = st.file_uploader(
            "Source documents (PDF · TXT · CSV)",
            type=["pdf", "txt", "csv"],
            accept_multiple_files=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            interactive = st.checkbox("💬 Ask clarification questions", value=True,
                help="Factory asks up to 5 clarifying questions before building.")
        with c2:
            skip_opt = st.checkbox("⚡ Skip optimiser (faster)", value=False,
                help="Skip the 3-pass optimisation loop. Use for quick demos.")

        run_clicked = st.button("▶  Run ForgeAI", type="primary", use_container_width=True)

    with right:
        st.markdown("""
        <div class="card">
          <h3>✨ What you'll get</h3>
          <ul>
            <li>📋 Structured requirements &amp; groundability check</li>
            <li>🤖 Agent definition with RAG configuration</li>
            <li>🧪 20 auto-generated evaluation cases</li>
            <li>📊 Initial &amp; final scorecards</li>
            <li>🔄 Bounded optimisation log (≤3 passes)</li>
            <li>📄 Downloadable final report</li>
          </ul>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div class="card" style="margin-top:.9rem">
          <h3>⏱ How long?</h3>
          <p style="font-size:.9rem;color:#2a5060;margin:0">
            Typically <strong>2–5 minutes</strong>.<br>
            Tick <em>Skip optimiser</em> to finish in under a minute.
          </p>
          <p style="font-size:.8rem;color:#5a7a84;margin:.6rem 0 0">
            Speed depends on the model's API rate limit.
          </p>
        </div>
        """, unsafe_allow_html=True)

    # ── run ──────────────────────────────────────────────────────────────────
    if run_clicked:
        if not brief.strip():
            st.error("⚠️ Enter a brief before starting.")
        elif not uploads:
            st.error("⚠️ Upload at least one source document.")
        else:
            run_id   = uuid.uuid4().hex[:10]
            run_dir  = ARTIFACTS / "ui_runs" / run_id
            docs_dir = run_dir / "uploads"
            docs_dir.mkdir(parents=True, exist_ok=True)
            for u in uploads:
                (docs_dir / Path(u.name).name).write_bytes(u.getvalue())

            cmd = [sys.executable, str(ROOT / "forge_factory.py"),
                   "--brief", brief.strip(),
                   "--docs",  str(docs_dir.resolve()),
                   "--out-dir", str(run_dir.resolve())]
            if interactive: cmd.append("--interactive")
            if skip_opt:    cmd.append("--skip-opt")

            prog = st.progress(0, text="🚀 Starting ForgeAI…")
            with st.spinner("Building and evaluating — please wait…"):
                try:
                    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
                    prog.progress(100, text="✅ Done!")
                except Exception as exc:
                    st.error(f"Could not launch ForgeAI: {exc}")
                    result = None

            if result:
                if result.returncode != 0:
                    st.error("❌ Factory run failed.")
                    with st.expander("Show error log"):
                        st.code((result.stdout + result.stderr)[-6000:], language="text")
                else:
                    st.balloons()
                    st.success("✅ Agent built, evaluated, and ready!")

                    agent_path = run_dir / "agent_definition_optimized.json"
                    if not agent_path.exists():
                        agent_path = run_dir / "agent_definition.json"
                    st.session_state["active_agent_path"] = str(agent_path.resolve())

                    # score metrics
                    score_p = run_dir / "judge_report_final.json"
                    if not score_p.exists():
                        score_p = run_dir / "judge_report_initial.json"
                    if score_p.exists():
                        s = read_json(score_p).get("summary", {})
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Cases passed",    f"{s.get('passed',0)}/{s.get('total_cases',0)}")
                        m2.metric("Grounded",         f"{s.get('grounded_pct',0):.0f}%")
                        m3.metric("Facts correct",    f"{s.get('correct_pct',0):.0f}%")
                        m4.metric("Refusal correct",  f"{s.get('refusal_pct', s.get('correct_pct',0)):.0f}%")

                    rpt = run_dir / "final_report.md"
                    if rpt.exists():
                        with st.expander("📄 View final report", expanded=True):
                            st.markdown(rpt.read_text(encoding="utf-8"))
                        st.download_button(
                            "⬇ Download final_report.md",
                            data=rpt.read_bytes(), file_name="final_report.md",
                            mime="text/markdown",
                        )
                    st.info("Switch to **💬 Chat with an agent** in the sidebar to try it out!", icon="💡")


# ══════════════════════════════════════════════════════════════════════════════
#  CHAT PAGE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "💬  Chat with an agent":

    st.markdown("""
    <div class="hero">
      <h1>💬 Chat with an agent</h1>
      <p>Ask questions grounded in the agent's documents.<br>
         Every answer cites its source — hallucinations are refused.</p>
      <span class="badge">🔍 Grounded answers</span>
      <span class="badge">📄 Source citations</span>
      <span class="badge">🚫 Out-of-scope refusals</span>
    </div>
    """, unsafe_allow_html=True)

    agents = find_agents()
    if not agents:
        st.info("No agents yet. Build one on the **🔨 Build an agent** page.", icon="🤖")
        st.stop()

    # ── agent selector ────────────────────────────────────────────────────────
    labels = [friendly_label(p) for p in agents]
    active = st.session_state.get("active_agent_path")
    default = next((i for i, p in enumerate(agents) if str(p) == active), 0)
    sel = st.selectbox("🤖 Choose an agent", labels, index=default)
    sel_path = agents[labels.index(sel)]

    if st.session_state.get("chat_agent") != str(sel_path):
        st.session_state["chat_agent"]    = str(sel_path)
        st.session_state["chat_messages"] = []

    # ── load ──────────────────────────────────────────────────────────────────
    try:
        runner = load_agent(str(sel_path), sel_path.stat().st_mtime)
    except Exception as exc:
        st.error(f"Could not load agent: {exc}")
        st.stop()

    # ── agent info card ───────────────────────────────────────────────────────
    try:
        defn = read_json(sel_path)
        name = defn.get("name", "Agent")
        docs = [Path(d).name for d in defn.get("documents", [])]
        req  = defn.get("requirements_snapshot", {})
        in_s = req.get("scope", {}).get("in_scope", [])
        ref  = req.get("must_refuse_topics", [])

        green = "".join(f'<span class="tag tag-green">✅ {t}</span>' for t in in_s[:5])
        red   = "".join(f'<span class="tag tag-red">🚫 {t}</span>' for t in ref[:3])
        doc_s = " &nbsp;·&nbsp; ".join(f"<code>{d}</code>" for d in docs)

        st.markdown(f"""
        <div class="agent-card">
          <div class="name">🤖 {name}</div>
          <div class="docs">Documents: {doc_s}</div>
          <div>
            {"<strong>Answers:</strong> " + green if green else ""}
          </div>
          <div style="margin-top:.3rem">
            {"<strong>Refuses:</strong> " + red if red else ""}
          </div>
        </div>
        """, unsafe_allow_html=True)
    except Exception:
        pass

    # ── top bar ───────────────────────────────────────────────────────────────
    bar_l, bar_r = st.columns([5, 1])
    with bar_r:
        if st.button("🗑 Clear", use_container_width=True):
            st.session_state["chat_messages"] = []
            st.rerun()

    st.divider()

    msgs = st.session_state.setdefault("chat_messages", [])

    # ── render chat history ───────────────────────────────────────────────────
    for m in msgs:
        if m["role"] == "user":
            st.markdown(
                f'<div style="display:flex;justify-content:flex-end;margin:.5rem 0">'
                f'<div>'
                f'<div class="bubble-user">{m["content"]}</div>'
                f'<div class="bubble-time" style="text-align:right">{m.get("time","")}</div>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
        else:
            refuse = is_refusal(m["content"])
            cls    = "bubble-refuse" if refuse else "bubble-ai"
            icon   = "🚫" if refuse else "🤖"
            pills  = "".join(
                f'<span class="source-pill">📄 {s}</span>'
                for s in m.get("sources", [])
            )
            st.markdown(
                f'<div style="margin:.5rem 0">'
                f'<div class="{cls}"><strong>{icon} Agent</strong><br>{m["content"]}</div>'
                + (f'<div style="margin-top:.3rem">{pills}</div>' if pills else "")
                + f'<div class="bubble-time">{m.get("time","")}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ── example chips (empty state) ───────────────────────────────────────────
    if not msgs:
        st.markdown(
            "<p style='color:#0b2d3d;font-size:.9rem;margin:.6rem 0 .4rem'>"
            "💡 <strong>Try asking:</strong></p>",
            unsafe_allow_html=True,
        )
        examples = suggest_examples(sel_path, defn if "defn" in locals() else {})
        cols = st.columns(3)
        for i, ex in enumerate(examples):
            if cols[i % 3].button(ex, key=f"ex_{sel_path.parent.name}_{i}", use_container_width=True):
                st.session_state["_pending"] = ex
                msgs.append({"role": "user", "content": ex, "time": now_str()})
                st.rerun()

    # ── chat input ────────────────────────────────────────────────────────────
    question = st.chat_input("Ask about the documents…")
    pending  = st.session_state.pop("_pending", None) or question

    if question and not pending == question:
        # question already set above from chat_input
        pass

    if question and pending == question:
        msgs.append({"role": "user", "content": question, "time": now_str()})

    if pending:
        with st.spinner("🔍 Searching documents…"):
            try:
                resp   = runner.run(pending)
                ans    = resp.get("answer", "")
                srcs   = resp.get("sources", [])
                msgs.append({"role": "assistant", "content": ans,
                             "sources": srcs, "time": now_str()})
                st.session_state["chat_messages"] = msgs
                st.rerun()
            except Exception as exc:
                err = str(exc)
                st.error(f"Agent error: {err}")
                if "429" in err or "rate" in err.lower():
                    st.warning(
                        "⏳ **Rate limit hit.** Wait 10–15 seconds then try again, "
                        "or switch to a model with higher TPM.", icon="⚠️"
                    )
