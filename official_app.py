from pathlib import Path
import streamlit as st
import rag

st.set_page_config(page_title="Dr. H N National College of Engineering", page_icon="🎓", layout="wide")

if "college_messages" not in st.session_state:
    st.session_state.college_messages = []

if "college_pending_prompt" not in st.session_state:
    st.session_state.college_pending_prompt = None

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&family=Playfair+Display:wght@700&display=swap');
:root { --navy:#111f3d; --navy2:#1a2d54; --gold:#d6b05f; --ink:#182238; --paper:#f6f7f9; --border:#e7e9ef; }
html, body, [class*="css"] { font-family:'Montserrat',sans-serif; }
[data-testid="stHeader"] { display:none; }
[data-testid="stToolbar"] { display:none; }
[data-testid="stSidebar"] { display:none; }
.stApp { background:#fff; }
.block-container { max-width:none; padding:0; }

.topbar { background:var(--navy); color:#fff; height:38px; display:flex; align-items:center; }
.topbar-inner { width:min(1180px,92%); margin:auto; display:flex; justify-content:space-between; align-items:center; font-size:12px; }
.topbar-left { display:flex; gap:28px; }
.erp { border:1px solid rgba(255,255,255,.45); border-radius:5px; padding:6px 11px; color:#fff; text-decoration:none; }

.header { background:#fff; border-bottom:1px solid #edf0f4; }
.header-inner { width:min(1180px,92%); height:116px; margin:auto; display:flex; align-items:center; justify-content:space-between; }
.brand { display:flex; align-items:center; gap:12px; }
.seal { width:66px; height:66px; border-radius:50%; border:5px solid #1a2d54; display:grid; place-items:center; color:#1a2d54; font-weight:800; font-size:19px; background:#fff; }
.brand-name { color:var(--navy); line-height:1.05; }
.brand-name strong { display:block; font-size:22px; letter-spacing:.2px; }
.brand-name span { display:block; font-size:12px; margin-top:7px; color:#c59a45; font-weight:700; }
.hn { display:flex; align-items:center; gap:10px; text-align:right; }
.portrait { width:58px; height:58px; border-radius:50%; border:3px solid var(--navy); background:linear-gradient(135deg,#d9c397,#79552f); display:grid; place-items:center; color:white; font-weight:800; }
.hn-copy strong { display:block; color:var(--navy); }
.hn-copy span { color:#b58a3d; font-size:12px; }

.nav { background:#fff; border-top:1px solid #f1f2f5; height:52px; position:sticky; top:0; z-index:20; box-shadow:0 4px 12px rgba(20,34,64,.05); }
.nav-inner { width:min(1180px,92%); margin:auto; height:52px; display:flex; align-items:center; justify-content:center; gap:28px; }
.nav a { color:var(--navy); text-decoration:none; font-size:12px; font-weight:700; text-transform:uppercase; }

.hero { height:430px; position:relative; background:#cbd4df; overflow:hidden; }
.hero img { width:100%; height:100%; object-fit:cover; }
.hero-overlay { position:absolute; inset:0; background:linear-gradient(90deg,rgba(11,24,51,.78) 0%,rgba(11,24,51,.34) 48%,rgba(11,24,51,.02) 100%); }
.hero-copy { position:absolute; left:max(4%,calc((100% - 1180px)/2)); top:100px; max-width:560px; color:#fff; }
.hero-copy .eyebrow { color:#f2cf82; font-size:13px; font-weight:800; letter-spacing:2px; }
.hero-copy h1 { font-family:'Playfair Display',serif; font-size:48px; line-height:1.05; margin:12px 0 18px; }
.hero-copy p { font-size:15px; line-height:1.7; max-width:500px; }
.hero-actions { display:flex; gap:10px; margin-top:22px; }
.hero-actions a { text-decoration:none; padding:12px 18px; border-radius:3px; font-size:12px; font-weight:800; }
.primary { background:#d6b05f; color:#111f3d; }
.secondary { border:1px solid #fff; color:#fff; }

.quick { background:#fff; border-bottom:1px solid var(--border); }
.quick-inner { width:min(1180px,92%); margin:auto; min-height:70px; display:grid; grid-template-columns:repeat(5,1fr); }
.quick-inner a { display:flex; align-items:center; justify-content:center; color:var(--navy); text-decoration:none; font-size:12px; font-weight:800; border-right:1px solid var(--border); }
.quick-inner a:last-child { border-right:0; background:var(--navy); color:#fff; }

.section { padding:74px 0; }
.section-inner { width:min(1180px,92%); margin:auto; }
.about-grid { display:grid; grid-template-columns:1.1fr .9fr; gap:54px; align-items:center; }
.kicker { color:#b58a3d; text-transform:uppercase; letter-spacing:2px; font-size:12px; font-weight:800; }
.section h2 { color:var(--navy); font-family:'Playfair Display',serif; font-size:38px; margin:8px 0 18px; }
.section p { color:#4c5567; line-height:1.85; font-size:14px; }
.about-photo { height:390px; border-radius:4px; overflow:hidden; }
.about-photo img { width:100%; height:100%; object-fit:cover; }
.outline-btn { display:inline-block; margin-top:18px; border:1px solid var(--navy); color:var(--navy); padding:11px 16px; text-decoration:none; font-size:12px; font-weight:800; }

.programs { background:var(--paper); }
.center { text-align:center; }
.program-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:18px; margin-top:32px; }
.program-card { background:#fff; border:2px solid #b7c0d1; border-radius:8px; padding:24px; min-height:220px; box-shadow:0 10px 28px rgba(17,31,61,.12); }
.program-card .icon { width:48px; height:48px; border-radius:50%; background:#eef1f7; color:var(--navy); display:grid; place-items:center; font-size:20px; font-weight:800; }
.program-card h3 { color:var(--navy); font-size:15px; min-height:38px; }
.program-card p { font-size:12px; line-height:1.65; }

.why-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:18px; margin-top:28px; }
.why-card { border:2px solid #b7c0d1; border-top:5px solid var(--gold); background:#fff; padding:26px; border-radius:8px; box-shadow:0 10px 28px rgba(17,31,61,.12); }
.why-card h3 { color:var(--navy); font-size:16px; }
.why-card p { font-size:12px; }

.chat-section { background:var(--navy); padding:48px 0; }
.chat-inner { width:min(1180px,92%); margin:auto; display:grid; grid-template-columns:.65fr 1.35fr; gap:36px; align-items:center; }
.chat-copy { color:#fff; }
.chat-copy h2 { color:#fff; font-family:'Playfair Display',serif; font-size:34px; margin:6px 0 12px; }
.chat-copy p { color:#d8dfec; }
.chat-box { background:#fff; border-radius:12px; padding:18px; min-height:250px; }
[data-testid="stChatMessage"] { border:0; box-shadow:none; border-radius:12px; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"],
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] strong,
[data-testid="stChatMessage"] li {
  color:#000000 !important;
  font-weight:700;
}
[data-testid="stChatInput"] textarea { border:1px solid #dfe4ed !important; border-radius:10px !important; }

.footer { background:#0b1731; color:#bfc8d8; padding:38px 0 18px; }
.footer-inner { width:min(1180px,92%); margin:auto; }
.footer-grid { display:grid; grid-template-columns:1.5fr repeat(3,1fr); gap:36px; }
.footer h3 { color:#fff; font-size:14px; }
.footer a { color:#bfc8d8; text-decoration:none; display:block; font-size:12px; margin:8px 0; }
.copyright { border-top:1px solid rgba(255,255,255,.10); margin-top:28px; padding-top:16px; font-size:11px; }

.guide-suggestions { display:flex; flex-wrap:wrap; gap:8px; margin:10px 0 4px; }
.guide-suggestions button { background:#eef2f8 !important; color:#111f3d !important; border:1px solid #d8deea !important; border-radius:999px !important; padding:.35rem .8rem !important; font-size:12px !important; font-weight:700 !important; }

.compare-section { background:#eef2f8; }
.compare-grid { display:grid; grid-template-columns:1fr 1fr 1fr; gap:16px; margin-top:30px; }
.compare-col { background:#fff; border:2px solid #7f8da5; border-radius:10px; padding:22px; min-height:170px; box-shadow:0 10px 26px rgba(17,31,61,.10); }
.compare-col.hnnce { border:3px solid var(--gold); background:#fffdf7; }
.compare-col h3 { color:var(--navy); font-size:16px; margin-top:0; }
.compare-col ul { margin:10px 0 0; padding-left:18px; color:#28364d; }
.compare-col li { margin:8px 0; line-height:1.5; font-size:13px; }
.compare-badge { display:inline-block; background:var(--navy); color:#fff; border-radius:999px; padding:6px 10px; font-size:10px; font-weight:800; letter-spacing:.5px; }

@media (max-width:800px) {
  .topbar-left span:last-child { display:none; }
  .header-inner { height:auto; min-height:95px; }
  .hn { display:none; }
  .brand-name strong { font-size:15px; }
  .seal { width:54px; height:54px; }
  .nav { overflow-x:auto; }
  .nav-inner { justify-content:flex-start; width:max(760px,92%); }
  .hero { height:390px; }
  .hero-copy { top:70px; left:5%; }
  .hero-copy h1 { font-size:34px; }
  .quick-inner { grid-template-columns:1fr; }
  .quick-inner a { min-height:52px; border-bottom:1px solid var(--border); }
  .about-grid, .chat-inner { grid-template-columns:1fr; }
  .program-grid { grid-template-columns:1fr; }
  .why-grid { grid-template-columns:1fr; }
  .footer-grid { grid-template-columns:1fr 1fr; }
  .compare-grid { grid-template-columns:1fr; }
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="topbar"><div class="topbar-inner">
<div class="topbar-left"><span>The National Education Society of Karnataka (Regd), Bengaluru 560004</span><span>CET: E305 &nbsp;&nbsp; COMED-K: E045</span></div>
<a class="erp" href="https://hnnc.accredia.in/sims/" target="_blank">ERP Login</a>
</div></div>
<div class="header"><div class="header-inner">
<div class="brand"><div class="seal">N</div><div class="brand-name"><strong>DR. H N NATIONAL COLLEGE<br>OF ENGINEERING</strong><span>AICTE APPROVED • ESTD. 2024</span></div></div>
<div class="hn"><div class="portrait">HN</div><div class="hn-copy"><strong>Dr H Narasimhaiah</strong><span>Padma Bhushan</span></div></div>
</div></div>
<div class="nav"><div class="nav-inner">
<a href="#about">About</a><a href="#programs">Academics</a><a href="#why">Admissions</a><a href="#infrastructure">Campus</a><a href="#chat">CollegeGPT</a><a href="#compare">HNNCE Advantage</a><a href="#footer">Contact</a>
</div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
<img src="https://drhnnce.org.in/wp-content/uploads/2025/09/168A4501.jpg" alt="Dr HNNCE campus">
<div class="hero-overlay"></div>
<div class="hero-copy">
<div class="eyebrow">ADMISSIONS OPEN 2026</div>
<h1>Building Tomorrow's<br>Technology Leaders</h1>
<p>Industry-focused engineering education rooted in 108 years of academic excellence.</p>
<div class="hero-actions"><a class="primary" href="#programs">Explore Programs</a><a class="secondary" href="#chat">Ask CollegeGPT</a></div>
</div></div>
<div class="quick"><div class="quick-inner>
<a href="#why">Approvals</a><a href="#footer">Contact Us</a><a href="#programs">Apply Now</a><a href="https://drhnnce.org.in/wp-content/uploads/2026/03/UG-Brochure.pdf" target="_blank">UG Brochure</a><a href="https://drhnnce.org.in/wp-content/uploads/2025/09/PG-Brochure-3_compressed.pdf" target="_blank">PG Brochure</a>
</div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="section" id="about"><div class="section-inner"><div class="about-grid">
<div><div class="kicker">The National Education Society</div><h2>Legacy of excellence</h2>
<p>The National Education Society is progressing on the footprints of the great visionary Dr. H. Narasimhaiah (HN). The present management has established engineering education in Bengaluru to provide students with strong technical foundations and holistic development.</p>
<p>With 108 years of educational heritage, the institution continues to inspire minds, shape futures, and uphold a tradition of academic distinction.</p>
<a class="outline-btn" href="https://drhnnce.org.in/about/" target="_blank">KNOW MORE</a></div>
<div class="about-photo"><img src="https://drhnnce.org.in/wp-content/uploads/2025/09/168A4597.jpg" alt="College facilities"></div>
</div></div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="section programs" id="programs"><div class="section-inner"><div class="center">
<div class="kicker">Undergraduate &amp; Postgraduate</div><h2>Programs Offered</h2>
<p>Choose a future-ready program designed for strong theoretical foundations and practical exposure.</p></div>
<div class="program-grid">
<div class="program-card"><div class="icon">CS</div><h3>Computer Science and Engineering</h3><p>Industry-oriented curriculum spanning fundamental and emerging computing topics.</p></div>
<div class="program-card"><div class="icon">IS</div><h3>Information Science and Engineering</h3><p>Build skills in data, information systems, software and enterprise technology.</p></div>
<div class="program-card"><div class="icon">EC</div><h3>Electronics and Communication Engineering</h3><p>Embedded systems, communication systems and signal processing.</p></div>
<div class="program-card"><div class="icon">AI</div><h3>Artificial Intelligence and Data Science</h3><p>Learn AI technologies and apply them to solve real-life problems.</p></div>
</div></div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="section" id="why"><div class="section-inner"><div class="center">
<div class="kicker">Why Choose Us</div><h2>Education with purpose</h2></div>
<div class="why-grid">
<div class="why-card"><h3>Academic Excellence</h3><p>Strong academics supported by accomplished faculty and innovative teaching.</p></div>
<div class="why-card"><h3>Career Opportunities</h3><p>Industry-ready education, practical exposure and professional development.</p></div>
<div class="why-card"><h3>Holistic Development</h3><p>Sports, clubs, cultural forums and activities that develop confident graduates.</p></div>
</div></div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="section programs" id="infrastructure"><div class="section-inner"><div class="center">
<div class="kicker">Campus</div><h2>Our Infrastructure</h2>
<p>Modern classrooms and laboratories that inspire learning, innovation and collaboration.</p></div>
<div class="program-grid">
<div class="program-card"><h3>Multimedia Hall</h3><p>Collaborative teaching and multimedia presentations.</p></div>
<div class="program-card"><h3>Sports Ground</h3><p>Facilities for physical fitness and competitive sports.</p></div>
<div class="program-card"><h3>Programming Lab</h3><p>Modern computing facilities for practical learning.</p></div>
<div class="program-card"><h3>Advanced Laboratories</h3><p>Physics, chemistry and engineering laboratory infrastructure.</p></div>
</div></div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="chat-section" id="chat"><div class="chat-inner"><div class="chat-copy">
<div class="kicker" style="color:#e1bd70">AI COLLEGE AGENT</div><h2>Ask about admissions and academics</h2>
<p>Live answers from the official Dr. HNNCE website and uploaded open college documents.</p>
</div><div class="chat-box">
""", unsafe_allow_html=True)

def render_agent_sources(sources: list[dict]) -> None:
    if not sources:
        return
    with st.expander("Official sources & citations"):
        for source in sources:
            name = source["file"]
            if str(name).startswith("http"):
                st.markdown(f"**Official website:** [{name}]({name})")
            else:
                st.markdown(f"**{name}** · Page {source['page']}")
            st.caption(source.get("snippet", ""))

def render_guide_suggestions(suggestions: list[str], key_prefix: str) -> None:
    if not suggestions:
        return
    st.caption("Suggested next questions")
    columns = st.columns(min(3, len(suggestions)))
    for index, suggestion in enumerate(suggestions[:3]):
        if columns[index % len(columns)].button(suggestion, key=f"{key_prefix}_{index}", use_container_width=True):
            st.session_state.college_pending_prompt = suggestion
            st.rerun()

for message_index, msg in enumerate(st.session_state.college_messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            render_agent_sources(msg["sources"])
        if msg["role"] == "assistant" and msg.get("suggestions"):
            render_guide_suggestions(msg["suggestions"], f"guide_{message_index}")

prompt = st.chat_input("Ask CollegeGPT a question...")
if st.session_state.college_pending_prompt:
    prompt = st.session_state.college_pending_prompt
    st.session_state.college_pending_prompt = None
if prompt:
    history = list(st.session_state.college_messages)
    st.session_state.college_messages.append({"role":"user", "content":prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        if not rag.index_ready():
            st.warning("The PDF index is not ready. Click Rebuild index first.")
        else:
            try:
                result = rag.answer(prompt, history=history)
                st.markdown(result["answer"])
                render_agent_sources(result["sources"])
                st.session_state.college_messages.append({"role":"assistant", "content":result["answer"], "sources":result["sources"], "suggestions":result.get("suggestions", [])})
                render_guide_suggestions(result.get("suggestions", []), f"new_{len(st.session_state.college_messages)}")
            except Exception as exc:
                st.error(str(exc))

render_guide_suggestions([
    "What is the admission process?",
    "Tell me about the Computer Science program.",
    "What are the campus facilities like?",
    "How can I contact the administration?",
    "Is there an ERP system for students?",
    "What extracurricular activities are available?",
    "How is the placement assistance?",
    "Are there any scholarships offered?",
    "What is the fee structure for engineering courses?",
    "Can you provide more details about Dr. H. Narasimhaiah?",
], key_prefix="homepage_suggestion")

st.markdown("""
</div></div></div>
<div class="footer" id="footer"><div class="footer-inner"><div class="footer-grid">
<div><h3>Dr. H N National College of Engineering</h3><p>The National Education Society of Karnataka (Regd), Bengaluru 560004</p></div>
<div><h3>Courses</h3><a>CSE</a><a>ISE</a><a>ECE</a><a>AI &amp; DS</a></div>
<div><h3>Admission</h3><a>Undergraduate</a><a>MCA</a><a>MBA</a><a>Admission Help Desk</a></div>
<div><h3>Quick Links</h3><a>About</a><a>Campus</a><a>Academics</a><a>ERP Login</a></div>
</div><div class="copyright">© 2026 Dr. H N National College of Engineering. All rights reserved.<br><strong>DESIGNED BY — S. SRIVSTHSA | K. VARUN KUMAR | SYED AHAMED</strong></div></div></div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="section compare-section" id="compare"><div class="section-inner">
<div class="center"><div class="kicker">HNNCE Advantage</div><h2>Compare &amp; Choose With Confidence</h2>
<p>How Dr. HNNCE stands out when compared with an established Bengaluru engineering college.</p></div>
<div class="compare-grid">
<div class="compare-col hnnce"><div class="compare-badge">HNNCE EDGE</div><h3>Dr. HNNCE</h3><ul>
<li>108-year academic legacy through the National Education Society</li>
<li>Modern 2024-established engineering environment focused on emerging technologies</li>
<li>CSE, ISE, ECE and AI &amp; Data Science undergraduate choices</li>
<li>MBA and MCA postgraduate pathways</li>
<li>Merit scholarship focus with substantial awards</li>
<li>Strong clubs, NSS, sports, research and innovation forums</li>
</ul></div>
<div class="compare-col"><h3>Established Bengaluru Rival</h3><ul>
<li>Long-established campus systems and networks</li>
<li>Generally broader historical alumni reach</li>
<li>Multiple academic and research traditions</li>
<li>Competitive admissions and larger student community</li>
<li>Fee, placement and location details vary by program and year</li>
<li>Infrastructure and opportunities should be checked from current official data</li>
</ul></div>
<div class="compare-col"><h3>Why HNNCE Stands Out</h3><ul>
<li><strong>Fresh, future-focused engineering culture</strong> for in-demand disciplines</li>
<li><strong>Legacy-backed trust</strong> supported by the National Education Society</li>
<li><strong>Personalized campus attention</strong> in a developing institution</li>
<li><strong>Holistic growth</strong> through academics, sports and cultural clubs</li>
<li><strong>Scholarship opportunities</strong> for strong-performing students</li>
<li><strong>Clear admission codes:</strong> CET E305 and COMED-K E045</li>
</ul></div>
</div></div></div>
""", unsafe_allow_html=True)
