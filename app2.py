import streamlit as st
import time
import sqlite3
import hashlib

# ==========================================
# 0. DATABASE SETUP & HELPER FUNCTIONS
# ==========================================
def init_db():
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    # Users table to store credentials and learning style
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT, learning_style TEXT)''')
    # Progress table to track which topics are checked off per user
    c.execute('''CREATE TABLE IF NOT EXISTS progress 
                 (username TEXT, topic_key TEXT, is_completed BOOLEAN)''')
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password):
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hash_password(password)))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False # Username already exists
    conn.close()
    return success

def verify_user(username, password):
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username=? AND password=?', (username, hash_password(password)))
    user = c.fetchone()
    conn.close()
    return user is not None

def update_learning_style(username, style):
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    c.execute('UPDATE users SET learning_style=? WHERE username=?', (style, username))
    conn.commit()
    conn.close()

def get_learning_style(username):
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    c.execute('SELECT learning_style FROM users WHERE username=?', (username,))
    res = c.fetchone()
    conn.close()
    return res[0] if res else None

def load_user_progress(username):
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    c.execute('SELECT topic_key, is_completed FROM progress WHERE username=?', (username,))
    rows = c.fetchall()
    conn.close()
    return {row[0]: bool(row[1]) for row in rows}

def save_user_progress(username, topic_key, is_completed):
    conn = sqlite3.connect('edufuture_cloud.db')
    c = conn.cursor()
    # Check if entry exists
    c.execute('SELECT * FROM progress WHERE username=? AND topic_key=?', (username, topic_key))
    if c.fetchone():
        c.execute('UPDATE progress SET is_completed=? WHERE username=? AND topic_key=?', (is_completed, username, topic_key))
    else:
        c.execute('INSERT INTO progress (username, topic_key, is_completed) VALUES (?, ?, ?)', (username, topic_key, is_completed))
    conn.commit()
    conn.close()

# Initialize DB when app starts
init_db()


# ==========================================
# 1. PAGE CONFIGURATION & CUSTOM CSS (FUTURISTIC THEME)
# ==========================================
st.set_page_config(page_title="EduFuture Tracker", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
    <style>
    /* Dark theme background and futuristic glowing accents */
    .stApp {
        background-color: #0b0f19;
        color: #e2e8f0;
    }
    
    /* Fade-in animation for page transitions */
    .fade-in {
        animation: fadeIn 0.8s ease-in-out;
    }
    @keyframes fadeIn {
        0% { opacity: 0; transform: translateY(10px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    
    /* Styling for quote banners */
    .quote-box {
        background: linear-gradient(90deg, #1e1b4b, #312e81);
        border-left: 5px solid #818cf8;
        padding: 15px;
        border-radius: 5px;
        font-style: italic;
        margin-bottom: 20px;
        box-shadow: 0 4px 15px rgba(79, 70, 229, 0.3);
    }
    
    /* Progress bar custom colors */
    .stProgress > div > div > div {
        background-color: #6366f1;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 2. MOCK DATA & SYLLABUS STRUCTURE
# ==========================================
SYLLABUS = {
    "Science": {
        "Chemical Reactions & Equations": ["Chemical Equations", "Types of Chemical Reactions", "Oxidation & Reduction"],
        "Acids, Bases & Salts": ["Chemical properties of Acids", "pH Scale", "Importance of pH in everyday life"],
        "Light: Reflection & Refraction": ["Spherical Mirrors", "Refraction of Light", "Lenses"]
    },
    "Maths": {
        "Real Numbers": ["Fundamental Theorem of Arithmetic", "Irrational Numbers"],
        "Polynomials": ["Geometrical Meaning of Zeroes", "Relationship between Zeroes and Coefficients"],
    },
    "English": {"First Flight": ["A Letter to God", "Nelson Mandela", "Two Stories about Flying"]},
    "Hindi": {"Kshitij": ["Surdas Ke Pad", "Ram-Lakshman Parshuram Samvad"]},
    "SST": {"History": ["The Rise of Nationalism in Europe", "Nationalism in India"]},
    "Computer Science": {"IT Basics": ["Internet Basics", "Web Services", "HTML Intro"]}
}

# ==========================================
# 3. SESSION STATE INITIALIZATION
# ==========================================
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'current_subject' not in st.session_state:
    st.session_state.current_subject = None
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
# New Auth States
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = None
if 'progress' not in st.session_state:
    st.session_state.progress = {}
if 'learning_style' not in st.session_state:
    st.session_state.learning_style = None

def navigate_to(page_name, subject=None):
    st.session_state.page = page_name
    if subject:
        st.session_state.current_subject = subject

def get_subject_progress(subject):
    if subject not in SYLLABUS: return 0
    total_topics = sum(len(topics) for topics in SYLLABUS[subject].values())
    completed_topics = sum(1 for key, val in st.session_state.progress.items() if key.startswith(f"{subject}_") and val)
    return int((completed_topics / total_topics) * 100) if total_topics > 0 else 0

def logout():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.progress = {}
    st.session_state.learning_style = None
    navigate_to('home')

# ==========================================
# 4. PAGE RENDERING FUNCTIONS
# ==========================================

def render_home():
    """Renders the attractive landing page with Login/Signup."""
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    st.markdown("<h1 style='text-align: center; color: #818cf8; font-size: 4rem;'>EduFuture</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center;'>Your Personalized AI Progress Tracker</h3><hr>", unsafe_allow_html=True)
    
    st.markdown('<div class="quote-box">"Education is the passport to the future, for tomorrow belongs to those who prepare for it today." - Malcolm X</div>', unsafe_allow_html=True)
    
    # --- LOGIN / SIGNUP LOGIC ---
    if not st.session_state.logged_in:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.write("### Access Your Portal")
            tab_login, tab_signup = st.tabs(["Login", "Sign Up"])
            
            with tab_login:
                login_user = st.text_input("Username", key="login_user")
                login_pass = st.text_input("Password", type="password", key="login_pass")
                if st.button("Login", use_container_width=True):
                    if verify_user(login_user, login_pass):
                        st.session_state.logged_in = True
                        st.session_state.username = login_user
                        # Load user data from DB
                        st.session_state.progress = load_user_progress(login_user)
                        st.session_state.learning_style = get_learning_style(login_user)
                        st.success(f"Welcome back, {login_user}!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")
                        
            with tab_signup:
                reg_user = st.text_input("New Username", key="reg_user")
                reg_pass = st.text_input("New Password", type="password", key="reg_pass")
                if st.button("Sign Up", use_container_width=True):
                    if reg_user and reg_pass:
                        if create_user(reg_user, reg_pass):
                            st.success("Account created successfully! You can now log in.")
                        else:
                            st.error("Username already exists. Try another one.")
                    else:
                        st.warning("Please fill out both fields.")
    
    # --- LOGGED IN VIEW ---
    else:
        st.write(f"### Welcome, {st.session_state.username}! Choose Your Goal")
        
        # Adding a logout button on the top right
        col_space, col_logout = st.columns([8, 1])
        with col_logout:
            if st.button("Logout"):
                logout()
                st.rerun()

        col1, col2, col3 = st.columns(3)
        with col1:
            st.info("🎯 **Class 10 Boards**\n\nStart your personalized journey.")
            if st.button("Select Class 10", use_container_width=True):
                # If they haven't set a learning style in DB, send to assessment
                if not st.session_state.learning_style:
                    navigate_to('assessment')
                    st.rerun()
                else:
                    navigate_to('dashboard')
                    st.rerun()
                
        with col2:
            st.error("🚀 **JEE Mains / Adv**\n\n(Coming Soon)")
            st.button("Select JEE", disabled=True, use_container_width=True)
            
        with col3:
            st.success("🧬 **NEET**\n\n(Coming Soon)")
            st.button("Select NEET", disabled=True, use_container_width=True)
    
    st.markdown('</div>', unsafe_allow_html=True)


def render_assessment():
    """Renders the 5-question mock assessment and learning style selector."""
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    st.title("Let's Personalize Your Content 🧠")
    st.markdown('<div class="quote-box">"Knowing yourself is the beginning of all wisdom."</div>', unsafe_allow_html=True)
    
    st.write("We noticed you are new here! Let's figure out how you learn best and test your current baseline.")
    
    st.subheader("1. How do you prefer to learn?")
    style = st.radio("Select your learning style:", ["I like real-world Examples 🌍", "I prefer Visuals and Animations 🎬", "I like reading detailed Text 📚"])
    
    st.subheader("2. Quick Baseline Quiz (Science & Maths)")
    q1 = st.radio("Q1: What is the valency of Carbon?", ["2", "4", "6", "8"])
    q2 = st.radio("Q2: Which lens is used to correct Myopia?", ["Convex", "Concave", "Bifocal", "None"])
    q3 = st.radio("Q3: Are all rational numbers real numbers?", ["Yes", "No"])
    q4 = st.radio("Q4: Who wrote 'A Letter to God'?", ["G.L. Fuentes", "Nelson Mandela", "Robert Frost"])
    q5 = st.radio("Q5: What was the main aim of the French Revolution?", ["Monarchy", "Democracy & Nationalism", "Dictatorship"])
    
    if st.button("Submit & Generate My Course 🚀", type="primary"):
        with st.spinner("Analyzing your profile & curating YouTube teachers..."):
            # Save style to Database and Session State
            update_learning_style(st.session_state.username, style)
            st.session_state.learning_style = style
            time.sleep(2) 
            navigate_to('dashboard')
            st.rerun()
            
    st.markdown('</div>', unsafe_allow_html=True)


def render_dashboard():
    """Renders the main Class 10 subject dashboard."""
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    
    col1, col2 = st.columns([8, 1])
    with col1:
        if st.button("← Back to Home"):
            navigate_to('home')
            st.rerun()
    with col2:
        if st.button("Logout"):
            logout()
            st.rerun()
            
    st.title("Class 10 Board Dashboard 📊")
    st.markdown('<div class="quote-box">"Focus on the step in front of you, not the whole staircase."</div>', unsafe_allow_html=True)
    
    st.write("### Your Subjects")
    
    cols = st.columns(3)
    for index, subject in enumerate(SYLLABUS.keys()):
        with cols[index % 3]:
            with st.container(border=True):
                st.subheader(subject)
                progress = get_subject_progress(subject)
                st.progress(progress / 100.0, text=f"{progress}% Completed")
                if st.button(f"Study {subject} ➔", key=f"btn_{subject}"):
                    navigate_to('subject', subject)
                    st.rerun()
                    
    st.markdown('</div>', unsafe_allow_html=True)


def render_subject():
    """Renders the specific syllabus, resources, checklist, and AI doubt solver for a subject."""
    subject = st.session_state.current_subject
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    
    col1, col2 = st.columns([8, 1])
    with col1:
        if st.button("← Back to Dashboard"):
            navigate_to('dashboard')
            st.rerun()
    with col2:
        if st.button("Logout"):
            logout()
            st.rerun()
            
    st.title(f"📘 {subject} Workspace")
    st.markdown(f'<div class="quote-box">"Push yourself, because no one else is going to do it for you."</div>', unsafe_allow_html=True)
    
    progress = get_subject_progress(subject)
    st.progress(progress / 100.0, text=f"Overall {subject} Progress: {progress}%")
    st.divider()
    
    col_content, col_chat = st.columns([2, 1])
    
    with col_content:
        st.subheader("Curated Syllabus")
        for chapter, subtopics in SYLLABUS[subject].items():
            with st.expander(f"📁 Chapter: {chapter}"):
                for topic in subtopics:
                    state_key = f"{subject}_{chapter}_{topic}"
                    
                    col_check, col_res = st.columns([2, 1])
                    with col_check:
                        # Fetch initial value from session state (which was populated from DB at login)
                        initial_val = st.session_state.progress.get(state_key, False)
                        
                        # When checkbox changes, update both session state AND database
                        checked = st.checkbox(topic, value=initial_val, key=state_key)
                        if checked != initial_val:
                            st.session_state.progress[state_key] = checked
                            save_user_progress(st.session_state.username, state_key, checked)
                            st.rerun() # Refresh progress bar
                            
                    with col_res:
                        st.markdown("""
                            <a href='#' style='text-decoration:none; font-size:1.2rem;'>🎥</a> &nbsp;
                            <a href='#' style='text-decoration:none; font-size:1.2rem;'>📝</a> &nbsp;
                            <a href='#' style='text-decoration:none; font-size:1.2rem;'>❓</a>
                        """, unsafe_allow_html=True)
                        
    with col_chat:
        st.subheader("AI Doubt Solver 🤖")
        st.info(f"Ask any doubt related to {subject} here.")
        
        chat_container = st.container(height=400)
        with chat_container:
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
                    
        prompt = st.chat_input("Type your doubt here...")
        if prompt:
            st.session_state.chat_history.append({"role": "user", "content": prompt})
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(prompt)
                
            bot_reply = f"That's a great question about {subject}! Since this is a prototype, I am simulating an answer. In the real app, I will explain '{prompt}' perfectly."
            st.session_state.chat_history.append({"role": "assistant", "content": bot_reply})
            with chat_container:
                with st.chat_message("assistant"):
                    st.markdown(bot_reply)
                    
    st.markdown('</div>', unsafe_allow_html=True)


# ==========================================
# 5. MAIN ROUTER LOGIC
# ==========================================
if st.session_state.page == 'home':
    render_home()
elif st.session_state.page == 'assessment':
    # Security: kick to home if not logged in
    if not st.session_state.logged_in: navigate_to('home'); st.rerun()
    render_assessment()
elif st.session_state.page == 'dashboard':
    if not st.session_state.logged_in: navigate_to('home'); st.rerun()
    render_dashboard()
elif st.session_state.page == 'subject':
    if not st.session_state.logged_in: navigate_to('home'); st.rerun()
    render_subject()