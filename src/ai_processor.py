import google.generativeai as genai
import os
import json
import logging
from dotenv import load_dotenv

load_dotenv()

class AIProcessor:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            logging.warning("GEMINI_API_KEY not found in environment.")
        else:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')

    def extract_email(self, text):
        """
        Uses Gemini to extract the most likely contact email from website text.
        """
        if not text:
            return None
        
        try:
            prompt = f"""
            Identify the primary contact email address from the following text. 
            If there are multiple, choose the best one for general business inquiries.
            If no email is found, return "None".
            Only return the email address itself, no extra text.
            
            Text:
            {text}
            """
            response = self.model.generate_content(prompt)
            email = response.text.strip()
            if "None" in email or "none" in email.lower() or " " in email: # Basic validation
                 # Fallback regex could go here, but relying on AI as requested
                 if "@" not in email:
                     return None
            return email
        except Exception as e:
            logging.error(f"Error extracting email: {e}")
            return None

    def generate_email_content(self, business_name, business_type, tone, location):
        """
        Generates cold email subject and body.
        """
        try:
            prompt = f"""
            Write a cold email to a {business_type} named "{business_name}" located in {location}.
            
            Tone: {tone}
            
            Goal: Access if they are interested in digital marketing services to grow their business.
            
            Output strictly in JSON format with keys: "subject" and "body".
            """
            
            response = self.model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
            return json.loads(response.text)
        except Exception as e:
            logging.error(f"Error generating content: {e}")
            return {"subject": "Error generating subject", "body": "Error generating body"}
