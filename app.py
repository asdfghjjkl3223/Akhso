import streamlit as st
import google.generativeai as genai
from supabase import create_client, Client
import smtplib
from email.mime.text import MIMEText
import random
import time

# --- 1. CONFIGURATION ---
st.set_page_config(page_title="AI Viral Studio", page_icon="🚀", layout="wide")

try:
    GENAI_KEY = st.secrets["GEMINI_API_KEY"]
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
    
    EMAIL_SENDER = st.secrets["EMAIL_SENDER"]
    EMAIL_PASSWORD = st.secrets["EMAIL_PASSWORD"]
    
    ADMIN_EMAIL = st.secrets["ADMIN_EMAIL"]
    ADMIN_PASSWORD = st.secrets["ADMIN_PASSWORD"]
    WHATSAPP_NUMBER = st.secrets["WHATSAPP_NUMBER"]
except:
    st.error("⚠️ Secrets Missing! Please configure Streamlit Secrets.")
    st.stop()

genai.configure(api_key=GENAI_KEY)
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- 2. BACKEND FUNCTIONS ---

def send_otp(to_email):
    otp = str(random.randint(1000, 9999))
    msg = MIMEText(f"Your Verification OTP is: {otp}")
    msg['Subject'] = "AI Studio Login Code"
    msg['From'] = EMAIL_SENDER
    msg['To'] = to_email
    try:
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.sendmail(EMAIL_SENDER, to_email, msg.as_string())
        server.quit()
        return otp
    except Exception as e:
        st.error(f"OTP Error: Check Email App Password. Error: {e}")
        return None

def db_get_user(email):
    try:
        data = supabase.table('users').select("*").eq('email', email).execute()
        return data.data[0] if data.data else None
    except: return None

def db_create_user(email, password):
    try:
        data = {"email": email, "password": password, "credits": 2, "is_premium": False}
        supabase.table('users').insert(data).execute()
        return True
    except: return False

def db_update_credits(email, current):
    supabase.table('users').update({"credits": current - 1}).eq('email', email).execute()

# --- 3. AI GENERATION (CONSISTENT CHARACTER) ---
def generate_bundle(topic):
    model = genai.GenerativeModel('gemini-1.5-flash')
    prompt = f"""
    Act as a "Social Media AI Content Factory".
    TOPIC: {topic}
    
    INSTRUCTIONS:
    1. Create a consistent character (describe features like hair, eyes, clothes).
    2. Use this character in ALL image prompts.
    
    OUTPUT FORMAT (Text only, NO markdown blocks):
    
    [SECTION 1: VIDEO SCRIPT (60s Hinglish)]
    (Write hook, body, CTA)
    
    [SECTION 2: IMAGE PROMPTS (Consistent Character)]
    - Character: (Detailed description)
    - Prompt 1: (Scene + Character)
    - Prompt 2: (Scene + Character)
    - Prompt 3: (Scene + Character)
    
    [SECTION 3: SEO]
    - Title:
    - Tags:
    - Description:
    """
    response = model.generate_content(prompt)
    return response.text

# --- 4. SESSION STATE ---
if "user" not in st.session_state: st.session_state.user = None
if "is_admin" not in st.session_state: st.session_state.is_admin = False

# --- 5. AUTHENTICATION ---
if not st.session_state.user:
    col1, col2 = st.columns([1,1])
    with col1:
        st.title("🤖 AI Viral Studio")
        st.write("Script + Consistent Prompts + SEO")
    
    with col2:
        tab1, tab2 = st.tabs(["Login", "Register (OTP)"])
        
        # LOGIN
        with tab1:
            l_email = st.text_input("Email", key="le")
            l_pass = st.text_input("Password", type="password", key="lp")
            if st.button("Login"):
                if l_email == ADMIN_EMAIL and l_pass == ADMIN_PASSWORD:
                    st.session_state.user = {"email": "Admin", "is_premium": True, "credits": 9999}
                    st.session_state.is_admin = True
                    st.rerun()
                
                u = db_get_user(l_email)
                if u and u['password'] == l_pass:
                    st.session_state.user = u
                    st.session_state.is_admin = False
                    st.rerun()
                else: st.error("Wrong Credentials")

        # SIGNUP
        with tab2:
            if "otp_sent" not in st.session_state: st.session_state.otp_sent = False
            s_email = st.text_input("New Email", key="se")
            s_pass = st.text_input("New Password", type="password", key="sp")
            
            if not st.session_state.otp_sent:
                if st.button("Send OTP"):
                    if db_get_user(s_email): st.error("User Exists!")
                    else:
                        otp = send_otp(s_email)
                        if otp:
                            st.session_state.otp = otp
                            st.session_state.temp_e = s_email
                            st.session_state.temp_p = s_pass
                            st.session_state.otp_sent = True
                            st.success("OTP Sent!")
                            st.rerun()
            else:
                otp_in = st.text_input("Enter OTP")
                if st.button("Verify"):
                    if otp_in == st.session_state.otp:
                        db_create_user(st.session_state.temp_e, st.session_state.temp_p)
                        st.success("Account Created! Login Now.")
                        st.session_state.otp_sent = False
                    else: st.error("Wrong OTP")

else:
    # --- 6. ADMIN PANEL ---
    if st.session_state.is_admin:
        st.sidebar.title("👮‍♂️ Admin Panel")
        if st.sidebar.button("Logout"): 
            st.session_state.clear()
            st.rerun()
            
        st.title("Admin Dashboard")
        st.subheader("➕ Grant Premium")
        p_email = st.text_input("User Email:")
        if st.button("Activate Premium ✅"):
            supabase.table('users').update({"is_premium": True, "credits": 9999}).eq('email', p_email).execute()
            st.success(f"Activated for {p_email}")

        st.markdown("---")
        st.subheader("📋 Active Premium Users")
        try:
            users = supabase.table('users').select("*").eq('is_premium', True).execute().data
            for u in users:
                c1, c2 = st.columns([3, 1])
                c1.text(u['email'])
                if c2.button("❌ Revoke", key=u['email']):
                    supabase.table('users').update({"is_premium": False, "credits": 0}).eq('email', u['email']).execute()
                    st.rerun()
        except: st.error("No Data")

    # --- 7. USER PANEL ---
    else:
        # Refresh Data
        user = db_get_user(st.session_state.user['email'])
        
        st.sidebar.write(f"Logged in: {user['email']}")
        if user['is_premium']: st.sidebar.success("🌟 Premium Plan")
        else: st.sidebar.info(f"Credits Left: {user['credits']}")
        
        if st.sidebar.button("Logout"):
            st.session_state.clear()
            st.rerun()

        st.title("🏭 AI Viral Content Factory")
        
        # Check Credits
        if user['credits'] > 0 or user['is_premium']:
            topic = st.text_input("Enter Video Topic (e.g., Healthy Diet):")
            
            if st.button("🚀 Generate Bundle"):
                with st.spinner("Creating consistent character & script..."):
                    result = generate_bundle(topic)
                    st.markdown(result)
                    
                    if not user['is_premium']:
                        db_update_credits(user['email'], user['credits'])
                        st.toast("1 Credit Used")
                        time.sleep(2)
                        st.rerun()
        else:
            # PAYWALL
            st.error("❌ Free Credits Finished!")
            st.markdown("""
            ### 🔓 Unlock Unlimited Access
            - ✅ Unlimited Scripts & Prompts
            - ✅ Priority Support
            - ✅ **Price: ₹199 / Month**
            """)
            
            # WhatsApp Redirect
            msg = f"Hello! I want Premium Plan for email: {user['email']}"
            link = f"https://wa.me/{WHATSAPP_NUMBER}?text={msg.replace(' ', '%20')}"
            
            st.link_button("👉 Buy Now on WhatsApp", link)
            st.info("Click karein aur WhatsApp par message bhejein.")
