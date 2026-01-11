import pandas as pd
import os
import logging
from datetime import datetime

class ExcelManager:
    def __init__(self, file_path="data/leads.xlsx"):
        self.file_path = file_path
        os.makedirs(os.path.dirname(self.file_path), exist_ok=True)

    def save_leads(self, leads_data):
        """
        Saves a list of dictionaries to Excel. Appends if file exists? 
        For this workflow, we probably want to create/overwrite or update status.
        Let's assume we load existing, append new, or update.
        For simplicity in this flow: We take the processed dataframe and save it.
        """
        df = pd.DataFrame(leads_data)
        
        # Ensure columns exist
        required_cols = ["name", "website", "email", "subject", "body", "status", "timestamp"]
        for col in required_cols:
            if col not in df.columns:
                df[col] = ""

        try:
            # If file exists, we might want to read it to not lose old data, 
            # but user said "Update the sheet", implying persistence.
            if os.path.exists(self.file_path):
                 # simplistic append strategy: read old, concat new, drop duplicates on website?
                 old_df = pd.read_excel(self.file_path)
                 combined = pd.concat([old_df, df], ignore_index=True)
                 # dropped duplicates based on website if it exists
                 combined = combined.drop_duplicates(subset=['website'], keep='last')
                 combined.to_excel(self.file_path, index=False)
            else:
                df.to_excel(self.file_path, index=False)
            return self.file_path
        except Exception as e:
            logging.error(f"Error saving excel: {e}")
            return None
    
    def update_status(self, website, status):
        """
        Updates the status of a specific lead in the excel file.
        This is a bit slow for pandas (read/write whole file), but fine for small usage.
        """
        if not os.path.exists(self.file_path):
            return
            
        try:
            df = pd.read_excel(self.file_path)
            mask = df['website'] == website
            if mask.any():
                df.loc[mask, 'status'] = status
                df.loc[mask, 'timestamp'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                df.to_excel(self.file_path, index=False)
        except Exception as e:
            logging.error(f"Error updating status: {e}")
