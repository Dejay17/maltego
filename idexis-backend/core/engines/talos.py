import asyncio
from ddgs import DDGS
import re

class TalosAssetHarvester:
    """
    Talos Email / Asset Harvester
    Executes search engine dorking to natively harvest email addresses linked to a domain or name.
    """
    def __init__(self):
        self.ddgs = DDGS()

    async def harvest_emails(self, domain_or_name: str):
        results = set()
        
        # Build dork
        query = f'"{domain_or_name}" AND ("@gmail.com" OR "@yahoo.com" OR "@hotmail.com" OR "@{domain_or_name}")'
        if "." in domain_or_name:
            query = f'"{domain_or_name}" email OR contact'
            
        try:
            loop = asyncio.get_event_loop()
            search_results = await loop.run_in_executor(None, lambda: list(self.ddgs.text(query, max_results=10)))
            
            for res in search_results:
                text_blob = res.get('body', '') + " " + res.get('title', '')
                # Find emails using regex
                emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text_blob)
                for email in emails:
                    results.add(email.lower())
        except Exception as e:
            pass

        return list(results)
