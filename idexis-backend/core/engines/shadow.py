import logging
import asyncio
from ddgs import DDGS
import re
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class ShadowRecon:
    """
    IDEXIS Shadow Recon Engine
    Uses Search Engine Dorking (DuckDuckGo context) to find profiles that simple URL guessing misses.
    Hardened for direct, error-free multi-vector discovery.
    """
    
    def __init__(self):
        self.ddgs = DDGS()

    async def dork_search(self, username: str, full_name: Optional[str] = None) -> List[Dict]:
        """
        Perform shadow searches for the target using direct DuckDuckGo intelligence.
        """
        results = []
        
        # Method 1: Direct Intelligence (DuckDuckGo Context)
        query = f'"{username}"'
        if full_name:
            query = f'"{username}" OR "{full_name}"'
            
        try:
            # Note: ddgs.text is synchronous in some versions, or requires a wrapper.
            # Using loop.run_in_executor for safety if it blocks.
            loop = asyncio.get_event_loop()
            results_ddg = await loop.run_in_executor(None, lambda: list(self.ddgs.text(query, max_results=15, backend="lite")))
            
            for res in results_ddg:
                parsed = self._parse_result({
                    'href': res.get('href'),
                    'title': res.get('title'),
                    'body': res.get('body')
                }, "discovery_ddg", username)
                if parsed:
                    results.append(parsed)
        except Exception as e:
            logger.warning(f"Direct discovery search failed: {e}")

        # Method 2: Direct Fallback (Deep Platform Dorking)
        if len(results) < 5:
            queries = [
                f'site:instagram.com "{username}"',
                f'site:twitter.com "{username}"',
                f'site:linkedin.com "{username}"'
            ]
            for q in queries:
                try:
                    loop = asyncio.get_event_loop()
                    search_results = await loop.run_in_executor(None, lambda: list(self.ddgs.text(q, max_results=3, backend="lite")))
                    for res in search_results:
                        parsed = self._parse_result(res, "shadow_ddg_fallback", username)
                        if parsed:
                            results.append(parsed)
                except:
                    pass

        return self._deduplicate(results)

    def _parse_result(self, res, method, query_val):
        url = res.get('href') or res.get('url', '')
        title = res.get('title', '')
        body = res.get('body') or res.get('content', '')
        
        if not url: return None

        # Standardize URL
        url = url.split('?')[0].rstrip('/')

        # Expanded Platform Classification with specialized regex for profiles
        platform = "unknown"
        username = "Derived"

        patterns = {
            "instagram": r"instagram\.com/([a-zA-Z0-9._]+)",
            "twitter": r"(?:twitter\.com|x\.com)/([a-zA-Z0-9._]+)",
            "linkedin": r"linkedin\.com/in/([a-zA-Z0-9_-]+)",
            "facebook": r"facebook\.com/([a-zA-Z0-9.]+)",
            "tiktok": r"tiktok\.com/@([a-zA-Z0-9._-]+)",
            "github": r"github\.com/([a-zA-Z0-9-]+)",
            "pinterest": r"pinterest\.com/([a-zA-Z0-9._-]+)",
            "reddit": r"reddit\.com/user/([a-zA-Z0-9_-]+)",
            "telegram": r"t\.me/([a-zA-Z0-9._]+)",
            "steam": r"steamcommunity\.com/(?:id|profiles)/([a-zA-Z0-9._-]+)",
            "twitch": r"twitch\.tv/([a-zA-Z0-9._-]+)",
            "youtube": r"youtube\.com/@?([a-zA-Z0-9._-]+)"
        }

        # Filter out common non-profile noise
        noise = ['login', 'explore', 'p', 'reels', 'tags', 'search', 'home', 'people', 'public', 'video', 'groups', 'events', 'jobs']

        for p_name, pattern in patterns.items():
            match = re.search(pattern, url)
            if match:
                u = match.group(1)
                # Guard: If the extracted part looks like an email or contains @, it's a broken link
                if "@" in u or "." in u:
                    continue
                if u.lower() not in noise:
                    platform = p_name
                    username = u
                    break
        
        if platform == "unknown": return None
        
        return {
            "platform": platform,
            "url": url,
            "username": username,
            "status": "found",
            "confidence": "high" if query_val.lower() in title.lower() or query_val.lower() in url.lower() else "medium",
            "metadata": {
                "source": "Shadow Engine",
                "method": method,
                "snippet": body[:120] + "..." if body else "No snippet available."
            }
        }

    async def search_text(self, query: str, num_results: int = 5) -> List[Dict]:
        """
        Generic text search for high-intel targets.
        """
        results = []
        try:
            loop = asyncio.get_event_loop()
            raw_hits = await loop.run_in_executor(None, lambda: list(self.ddgs.text(query, max_results=num_results, backend="lite")))
            
            for r in raw_hits:
                parsed = {
                    "platform": "generic_intel",
                    "url": r.get('href'),
                    "title": r.get('title'),
                    "body": r.get('body'),
                    "source": "DDGS_DISCOVERY"
                }
                # Try to classify platform
                for p_name in ['instagram', 'twitter', 'linkedin', 'facebook', 'tiktok', 'github', 'pinterest', 'reddit']:
                    if parsed['url'] and f"{p_name}.com" in parsed['url']:
                        parsed['platform'] = p_name
                        break
                        
                results.append(parsed)
        except Exception as e:
            logger.warning(f"Shadow text search error: {e}")
            
        return results

    async def institutional_search(self, name: str, location: Optional[str] = None) -> List[Dict]:
        """
        Institutional Discovery: Hunts for professional and educational artifacts.
        """
        results = []
        
        query = f'"{name}" (site:linkedin.com OR site:researchgate.net OR site:academia.edu OR site:zoominfo.com)'
        if location:
            query = f'"{name}" "{location}" (site:linkedin.com OR site:researchgate.net OR site:academia.edu)'
        
        try:
            loop = asyncio.get_event_loop()
            raw_hits = await loop.run_in_executor(None, lambda: list(self.ddgs.text(query, max_results=10, backend="lite")))
            
            for res in raw_hits:
                parsed = self._parse_result({
                    'href': res.get('href'),
                    'title': res.get('title'),
                    'body': res.get('body')
                }, "institutional_discovery", name)
                
                if parsed:
                    url = parsed['url']
                    ctype = "General"
                    if ".edu" in url: ctype = "Education"
                    elif "linkedin" in url: ctype = "Professional"
                    
                    parsed['metadata']['connection_type'] = ctype
                    if ctype in ["Education", "Professional"]:
                        parsed['category'] = "Institutional"
                    
                    results.append(parsed)
        except Exception as e:
             logger.debug(f"Institutional search failure: {e}")
                
        return self._deduplicate(results)

    def _deduplicate(self, results):
        unique = {}
        for r in results:
            if r['url'] not in unique:
                unique[r['url']] = r
        return list(unique.values())
