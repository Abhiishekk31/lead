import streamlit as st
import pandas as pd
import logging
import os
from dotenv import load_dotenv
from src.scraper import LeadScraper
from src.ai_processor import AIProcessor
from src.email_sender import EmailSender
from src.excel_manager import ExcelManager
from src.utils import fetch_website_content

# Configure logging
logging.basicConfig(level=logging.INFO)

st.set_page_config(page_title="Lead Machine", layout="wide")

st.title("🚀 Lead Machine: Automate Your Outreach")

with st.expander("ℹ️ How it works", expanded=False):
    st.markdown("""
    1. **Finds Leads**: Scrapes Google Maps via Apify.
    2. **Extracts Emails**: Visits websites and uses AI to find emails.
    3. **Writes Emails**: Generates personalized cold emails using AI.
    4. **Sends**: Sends via your Gmail account.
    5. **Tracks**: Saves everything to an Excel file.
    """)

# Sidebar for API Keys configuration
with st.sidebar:
    # Reload env vars in case file changed manually
    load_dotenv(override=True)
    
    st.header("Configuration")
    st.info("Edit your configuration below. Changes will be saved to .env.")
    
    # Load current env vars or defaults
    current_apify = os.getenv("APIFY_TOKEN", "")
    current_gemini = os.getenv("GEMINI_API_KEY", "")
    current_gmail_user = os.getenv("GMAIL_USER", "")
    current_gmail_pass = os.getenv("GMAIL_APP_PASSWORD", "")
    
    with st.form("config_form"):
        apify_key = st.text_input("Apify API Token", value=current_apify, type="password")
        gemini_key = st.text_input("Gemini API Key", value=current_gemini, type="password")
        gmail_user = st.text_input("Gmail Address", value=current_gmail_user)
        gmail_pass = st.text_input("Gmail App Password", value=current_gmail_pass, type="password")
        
        save_config = st.form_submit_button("Save Configuration")

    if save_config:
        # Save to .env file
        env_content = f"APIFY_TOKEN={apify_key}\nGEMINI_API_KEY={gemini_key}\nGMAIL_USER={gmail_user}\nGMAIL_APP_PASSWORD={gmail_pass}\n"
        with open(".env", "w") as f:
            f.write(env_content)
        os.environ["APIFY_TOKEN"] = apify_key
        os.environ["GEMINI_API_KEY"] = gemini_key
        os.environ["GMAIL_USER"] = gmail_user
        os.environ["GMAIL_APP_PASSWORD"] = gmail_pass
        st.success("Configuration saved to .env!")
        st.rerun()

# Initialize modules with keys if provided, else falls back to env
scraper = LeadScraper(api_key=apify_key if apify_key else None)
ai_processor = AIProcessor(api_key=gemini_key if gemini_key else None)
email_sender = EmailSender(user=gmail_user if gmail_user else None, password=gmail_pass if gmail_pass else None)
excel_manager = ExcelManager()

# Form
with st.form("lead_form"):
    col1, col2 = st.columns(2)
    with col1:
        business_type = st.text_input("Business Type", placeholder="e.g. Digital Marketing Agency")
        location = st.text_input("Location", placeholder="e.g. New York, NY")
    with col2:
        num_leads = st.number_input("Number of Leads", min_value=1, max_value=50, value=5)
        tone = st.selectbox("Email Tone", ["Friendly", "Professional", "Simple"])
    
    dry_run = st.checkbox("Dry Run (Don't send emails, just generate and save)", value=True)
    
    submitted = st.form_submit_button("Start Workflow")

if submitted:
    if not business_type or not location:
        st.error("Please fill in Business Type and Location.")
    else:
        status_log = st.empty()
        table_placeholder = st.empty()
        
        # 1. Scrape
        status_log.info(f"🔍 Scraping {num_leads} {business_type} leads in {location}...")
        query = f"{business_type} in {location}"
        leads = scraper.scrape_leads(query=query, max_leads=num_leads)
        
        if not leads:
            st.error("No leads found or Apify error.")
        else:
            st.success(f"Found {len(leads)} leads. Processing...")
            
            processed_leads = []
            
            # Progress bar
            progress_bar = st.progress(0)
            
            for i, lead in enumerate(leads):
                status_log.info(f"Processing: {lead['name']}...")
                
                # 2. Extract Email
                lead['email'] = "N/A"
                if lead.get('website'):
                    try:
                        website_text = fetch_website_content(lead['website'])
                        if website_text:
                            extracted_email = ai_processor.extract_email(website_text)
                            if extracted_email:
                                lead['email'] = extracted_email
                    except Exception as e:
                        logging.error(f"Failed to process website {lead['website']}: {e}")

                # 3. Generate Content
                if lead['email'] and lead['email'] != "N/A":
                    content = ai_processor.generate_email_content(
                        business_name=lead['name'],
                        business_type=business_type,
                        tone=tone,
                        location=location
                    )
                    lead['subject'] = content.get('subject', 'Hello')
                    lead['body'] = content.get('body', 'Hi there.')
                    
                    # 4. Send Email
                    if not dry_run:
                        success, msg = email_sender.send_email(lead['email'], lead['subject'], lead['body'])
                        lead['status'] = "Sent" if success else f"Failed: {msg}"
                    else:
                        lead['status'] = "Generated (Dry Run)"
                else:
                    lead['subject'] = ""
                    lead['body'] = ""
                    lead['status'] = "Skipped (No Email)"
                
                lead['timestamp'] = pd.Timestamp.now()
                processed_leads.append(lead)
                progress_bar.progress((i + 1) / len(leads))
            
            # 5. Save
            file_path = excel_manager.save_leads(processed_leads)
            
            status_log.success("Workflow completed!")
            if file_path:
                st.markdown(f"**Data saved to:** `{file_path}`")
                
                # Show Data
                df = pd.DataFrame(processed_leads)
                st.dataframe(df)

                with open(file_path, "rb") as f:
                    st.download_button("Download Excel", f, file_name="leads.xlsx")
