import streamlit as st
import time
from src.gmail_client import fetch_recent_emails
from src.agent import analyze_email

# Page Config
st.set_page_config(page_title="Student Email Triage", page_icon="📨")

st.title("📨 Smart Inbox Triage")
st.caption("Powered by Gemini Flash & Gmail API")

# Sidebar for Controls
with st.sidebar:
    num_emails = st.slider("Emails to check", 1, 10, 3)
    if st.button("🔄 Refresh Inbox", type="primary"):
        st.cache_data.clear() # Clear cache to fetch new data
        st.rerun()

# --- THE ORCHESTRATOR LOGIC ---

def process_inbox():
    # 1. Fetch
    with st.status("📥 Fetching emails from Gmail...", expanded=True) as status:
        raw_emails = fetch_recent_emails(max_results=num_emails)
        status.write(f"Found {len(raw_emails)} emails.")
        
        results = []
        
        # 2. Analyze (The Loop)
        progress_bar = st.progress(0)
        for i, email in enumerate(raw_emails):
            status.write(f" Analyzing: {email['subject'][:30]}...")
            
            analysis = analyze_email(email['full_text'])
            results.append({
                "original": email,
                "ai": analysis
            })
            
            # Update progress
            progress_bar.progress((i + 1) / len(raw_emails))
            time.sleep(0.5) # Prevent hitting rate limits
            
        status.update(label="✅ Processing Complete!", state="complete", expanded=False)
        return results

# Run the process
if 'data' not in st.session_state:
    st.session_state['data'] = None

if st.button("Check My Emails"):
    st.session_state['data'] = process_inbox()

# --- DISPLAY LOGIC ---

if st.session_state['data']:
    data = st.session_state['data']
    
    # Separate by Priority
    high_pri = [x for x in data if x['ai'].priority == 'high']
    med_pri = [x for x in data if x['ai'].priority == 'medium']
    low_pri = [x for x in data if x['ai'].priority == 'low']

    # 1. HIGH PRIORITY SECTION
    st.subheader(f"🔴 Action Required ({len(high_pri)})")
    for item in high_pri:
        with st.expander(f"**{item['original']['subject']}**", expanded=True):
            st.warning(f"**Summary:** {item['ai'].summary}")
            st.write(f"**Category:** {item['ai'].category}")
            st.caption(f"From: {item['original']['sender']}")

    # 2. MEDIUM PRIORITY SECTION
    st.subheader(f"🟡 Opportunities ({len(med_pri)})")
    for item in med_pri:
        with st.expander(f"{item['original']['subject']}"):
            st.info(f"**Summary:** {item['ai'].summary}")
            st.write(f"**Category:** {item['ai'].category}")

    # 3. LOW PRIORITY SECTION
    with st.expander(f"🟢 Low Priority / Spam ({len(low_pri)})"):
        for item in low_pri:
            st.text(f"{item['original']['subject']} -- [{item['ai'].category}]")