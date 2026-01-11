from apify_client import ApifyClient
import os
import logging
from dotenv import load_dotenv

load_dotenv()

class LeadScraper:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("APIFY_TOKEN")
        if not self.api_key:
            logging.warning("APIFY_TOKEN not found in environment.")
            self.client = None
        else:
            self.client = ApifyClient(self.api_key)

    def scrape_leads(self, query, max_leads=10):
        """
        Scrapes leads using the Google Maps Scraper actor.
        """
        if not self.client:
            logging.error("Apify client not initialized.")
            return []

        logging.info(f"Scraping leads for: {query}")
        
        # Actor ID for Google Maps Scraper: compass/crawler-google-places OR drobnikj/crawler-google-places
        # We'll use a popular one. 'compass/crawler-google-places' is standard.
        actor_id = "compass/crawler-google-places"
        
        run_input = {
            "searchStringsArray": [query],
            "maxCrawledPlaces": max_leads,
            "language": "en",
            "maxImages": 0,
            "maxCrawledPlacesPerSearch": max_leads,
        }

        try:
            run = self.client.actor(actor_id).call(run_input=run_input)
            dataset_items = self.client.dataset(run["defaultDatasetId"]).list_items().items
            
            leads = []
            for item in dataset_items:
                leads.append({
                    "name": item.get("title"),
                    "website": item.get("website"),
                    "phone": item.get("phone"),
                    "address": item.get("address"),
                    "category": item.get("categoryName"),
                    "location_url": item.get("url")
                })
            return leads
        except Exception as e:
            logging.error(f"Error scraping leads: {e}")
            return []
