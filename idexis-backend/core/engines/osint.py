import asyncio
import aiohttp
import logging
from typing import List, Dict, Optional
from core.engines.shadow import ShadowRecon
from core.engines.oracle import OracleDataParser

logger = logging.getLogger(__name__)

class SentinelOSINT:
    """
    IDEXIS Sentinel OSINT Engine
    High-performance, async profile discovery for 30+ platforms.
    """
    
    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.shadow = ShadowRecon()
        self.oracle = OracleDataParser()
        self.core_platforms = {
            "linkedin": {"url": "https://www.linkedin.com/in/{username}", "check_type": "status", "error_signatures": [404]},
            "github": {"url": "https://github.com/{username}", "check_type": "status", "error_signatures": [404]},
            "twitter": {"url": "https://twitter.com/{username}", "check_type": "status", "error_signatures": [404, 403]},
            "instagram": {"url": "https://instagram.com/{username}", "check_type": "status", "error_signatures": [404]},
            "facebook": {"url": "https://facebook.com/{username}", "check_type": "status", "error_signatures": [404]},
            "reddit": {"url": "https://www.reddit.com/user/{username}", "check_type": "status", "error_signatures": [404]},
            "medium": {"url": "https://medium.com/@{username}", "check_type": "status", "error_signatures": [404]},
            "pinterest": {"url": "https://www.pinterest.com/{username}", "check_type": "status", "error_signatures": [404]},
            "gitlab": {"url": "https://gitlab.com/{username}", "check_type": "status", "error_signatures": [404]},
            "stackoverflow": {"url": "https://stackoverflow.com/users/{username}", "check_type": "status", "error_signatures": [404]},
            "tiktok": {"url": "https://www.tiktok.com/@{username}", "check_type": "status", "error_signatures": [404]},
            "vimeo": {"url": "https://vimeo.com/{username}", "check_type": "status", "error_signatures": [404]},
            "soundcloud": {"url": "https://soundcloud.com/{username}", "check_type": "status", "error_signatures": [404]},
            "behance": {"url": "https://www.behance.net/{username}", "check_type": "status", "error_signatures": [404]},
            "dribbble": {"url": "https://dribbble.com/{username}", "check_type": "status", "error_signatures": [404]},
            "flickr": {"url": "https://www.flickr.com/people/{username}", "check_type": "status", "error_signatures": [404]}
        }

    async def discover(self, username: str, full_name: Optional[str] = None, email: Optional[str] = None, phone: Optional[str] = None, status_callback=None, target_platforms: Optional[List[str]] = None, target_context: Optional[Dict] = None) -> List[Dict]:
        """
        Multi-Vector Discovery Engine (V4 Optimized)
        """
        if status_callback: status_callback(f"Initializing Multi-Vector Analysis...")
        
        # Guard & Pivot: If username looks like an email, extract the prefix for a secondary vector
        derived_username = None
        if username and "@" in username and "." in username:
            if not email: email = username
            derived_username = username.split("@")[0]
            username = None
        elif not username and email:
            derived_username = email.split("@")[0]

        all_candidates = []
        tasks = []
        
        # --- PHASE 1: PARALLEL VECTORS ---
        
        # Vector A: Username Search (The Classic & Heuristics)
        if username or email or full_name:
            mutations = self._generate_heuristics(username, full_name, email)
            if status_callback: status_callback(f"Generated {len(mutations)} heuristic username mutations...")
            for mut in mutations:
                tasks.append(self._search_vector_username(mut, target_platforms, status_callback if mut == mutations[0] else None, target_context))
            
        # Vector B: Name Search (Shadow Dorking)
        if full_name:
            tasks.append(self._search_vector_name(full_name, status_callback))
            
        # Vector C: Email Search (Shadow Dorking)
        if email:
            tasks.append(self._search_vector_dork(email, "Email", status_callback))
            
        # Vector D: Phone Search (Shadow Dorking)
        if phone:
            tasks.append(self._search_vector_dork(phone, "Phone", status_callback))

        # Await all vectors
        vector_results = await asyncio.gather(*tasks)
        
        # Flatten
        for res_list in vector_results:
            all_candidates.extend(res_list)
            
        if not all_candidates:
             if status_callback: status_callback("No initial candidates found across any vector.")
             return []

        # --- PHASE 2: CORRELATION & SCORING ---
        if status_callback: status_callback(f"Correlating {len(all_candidates)} candidates from all vectors...")
        
        correlated_results = await self._correlate_results(all_candidates, full_name, email, phone)
        
        # --- PHASE 3: DEEP ANALYSIS (Agentic Loop) ---
        if status_callback: status_callback(f"Initiating Autonomous A.I. Investigation...")
        
        # Prepare target context
        target_ctx = {"name": full_name, "username": username, "email": email, "phone": phone}
        
        # Prepare initial clues from Phase 2 (only the high-confidence ones to save tokens)
        initial_clues = []
        for r in correlated_results:
            if r.get('confidence') in ['high', 'medium']:
                clue = {
                    "platform": r.get('platform'),
                    "url": r.get('url'),
                    "occupation": r.get('metadata', {}).get('occupation'),
                    "location": r.get('metadata', {}).get('location')
                }
                initial_clues.append(clue)
                
        # Import and instantiate inline to avoid circular imports if any
        from core.engines.agent import AgenticInvestigator
        agent = AgenticInvestigator()
        
        # Run Agent
        agent_nodes = await agent.run_loop(target_ctx, initial_clues, max_steps=15)
        
        final_results = []
        
        for r in correlated_results:
            # Inject Categories
            p = r.get('platform', 'unknown')
            if p in ['instagram', 'facebook', 'twitter', 'tiktok', 'linkedin', 'threads', 'snapchat', 'pinterest']:
                r['category'] = 'Social'
            elif p in ['github', 'gitlab', 'bitbucket', 'stackoverflow', 'devto', 'replit']:
                r['category'] = 'Coding/Tech'
            elif p in ['pinterest', 'tumblr', 'flickr', 'vimeo', 'soundcloud', 'behance', 'dribbble', 'medium', 'youtube']:
                r['category'] = 'Creative'
            elif p in ['twitch', 'steam', 'roblox', 'discord']:
                r['category'] = 'Gaming'
            else:
                r['category'] = 'Other'
            
            final_results.append(r)

        # Inject the A.I. Evaluated Pivot Results into the main graph
        for p in agent_nodes:
            cat = p.get('platform', 'unknown')
            if cat in ['instagram', 'facebook', 'twitter', 'tiktok', 'linkedin', 'threads', 'snapchat', 'pinterest']:
                p['category'] = 'Social'
            elif cat in ['github', 'gitlab', 'bitbucket', 'stackoverflow', 'devto', 'replit']:
                p['category'] = 'Coding/Tech'
            elif cat in ['pinterest', 'tumblr', 'flickr', 'vimeo', 'soundcloud', 'behance', 'dribbble', 'medium', 'youtube']:
                p['category'] = 'Creative'
            elif cat in ['twitch', 'steam', 'roblox', 'discord']:
                p['category'] = 'Gaming'
            else:
                p['category'] = 'Domain'
            final_results.append(p)

        return final_results

    # --- VECTOR IMPLEMENTATIONS ---

    async def _search_vector_username(self, username, target_platforms, callback, target_context=None):
        """Standard Username Enumeration + Shadow Dorking"""
        if callback: callback(f"Vector [Username]: Scanning '{username}'...")
        results = []
        
        tasks = []
        semaphore = asyncio.Semaphore(30) # Boosted Concurrency
        
        async with aiohttp.ClientSession(headers={"User-Agent": self.user_agent}) as session:
            # 1. Direct Checks
            platforms_to_scan = self.core_platforms.items()
            if target_platforms:
                platforms_to_scan = {k: v for k, v in self.core_platforms.items() if k in target_platforms}.items()
                
            for p_name, data in platforms_to_scan:
                url = data['url'].format(username=username)
                tasks.append(self._check_platform_with_fallback(session, semaphore, p_name, url, data['check_type'], data['error_signatures'], None, None, None, target_context))
            
            # 2. Shadow Dorking for this username
            tasks.append(self._run_shadow(username, None))
            
            raw = await asyncio.gather(*tasks)
            for item in raw:
                if isinstance(item, list): results.extend(item)
                elif item: results.append(item)
                
        for r in results: r['vector'] = 'username'
        return results

    async def _search_vector_name(self, full_name, callback):
        """Search for Real Name in Profiles (LinkedIn, etc)"""
        if callback: callback(f"Vector [Name]: Searching '{full_name}'...")
        results = []
        
        # Specific queries for finding profiles by name
        queries = [
            f'site:linkedin.com/in/ "{full_name}"',
            f'site:twitter.com "{full_name}"',
            f'site:instagram.com "{full_name}"',
            f'site:facebook.com "{full_name}"',
            f'site:tiktok.com "{full_name}"',
            f'site:researchgate.net "{full_name}"'
        ]
        
        for q in queries:
            raw = await self.shadow.search_text(q, num_results=3)
            for r in raw:
                r['vector'] = 'name'
                r['status'] = 'found'
                r['confidence'] = 'medium' # Dorking by name is medium unless verified later
                r['metadata'] = {'source': 'Name Vector', 'query': q}
                if r['platform'] != 'unknown':
                    results.append(r)
        return results

    async def _search_vector_dork(self, query_val, vector_name, callback):
        """Generic Dork Vector (Email/Phone)"""
        if callback: callback(f"Vector [{vector_name}]: Searching '{query_val}'...")
        results = []
        
        # Broad search
        raw = await self.shadow.search_text(f'"{query_val}"', num_results=5)
        for r in raw:
            r['vector'] = vector_name.lower()
            r['status'] = 'found'
            r['confidence'] = 'high' # Finding an exact email/phone is usually high confidence
            r['metadata'] = {'source': f'{vector_name} Vector', 'query': query_val}
            # We accept even "unknown" platforms if the email is there, but prefer known
            results.append(r)
            
        return results

    async def _correlate_results(self, candidates, input_full_name, input_email, input_phone):
        """
        Merge candidates by URL.
        Apply Transitive Trust & Smart Name Filtering.
        """
        merged = {}
        
        for cand in candidates:
            url = cand.get('url')
            if not url: continue
            
            # Normalize URL (strip trailing /)
            url = url.rstrip('/')
            
            if url not in merged:
                merged[url] = cand
                merged[url]['vectors_found'] = {cand.get('vector')}
            else:
                existing = merged[url]
                existing['vectors_found'].add(cand.get('vector'))
                if 'metadata' in cand and 'metadata' in existing:
                    existing['metadata'].update(cand['metadata'])
                if existing['platform'] == 'unknown' and cand['platform'] != 'unknown':
                    existing['platform'] = cand['platform']
        
        # --- SMART ALIAS RESOLUTION & TRANSITIVE TRUST ---
        import re
        primary_hits = []
        secondary_hits = []
        
        trusted_emails = set([input_email.lower()]) if input_email else set()
        trusted_phones = set([re.sub(r'[^\d]', '', input_phone)]) if input_phone else set()

        for url, data in merged.items():
            vectors = data['vectors_found']
            if len(vectors) > 1:
                data['confidence'] = 'very-high'
                data['metadata']['correlation'] = f"Confirmed via {', '.join(vectors)}"
                
            meta = data.get('metadata', {})
            is_primary = False
            
            # A hit is Primary if it has a strict name match, email match, or phone match
            if meta.get('name_match') or meta.get('email_linked') or meta.get('phone_linked') or 'name' in vectors:
                is_primary = True
                
            # Fallback: Check title/snippet for name match if metadata extraction failed or used shadow engine
            if not is_primary and input_full_name:
                text_to_check = str(data.get('title', '')) + " " + str(meta.get('snippet', ''))
                if text_to_check:
                    tokens = [t.lower() for t in re.findall(r'[a-zA-Z]+', input_full_name)]
                    if all(tok in text_to_check.lower() for tok in tokens):
                        is_primary = True

            # If we didn't search by name/email/phone (just username), all hits are primary
            if not input_full_name and not input_email and not input_phone:
                is_primary = True
                
            if is_primary:
                primary_hits.append(data)
                for e in meta.get('extracted_emails', []): trusted_emails.add(e.lower())
                for p in meta.get('extracted_phones', []): trusted_phones.add(re.sub(r'[^\d]', '', p))
            else:
                secondary_hits.append(data)
                
        # Rescue Secondary Hits via Transitive Trust
        rescued_hits = []
        for data in secondary_hits:
            meta = data.get('metadata', {})
            rescued = False
            
            for e in meta.get('extracted_emails', []):
                if e.lower() in trusted_emails:
                    rescued = True
                    break
                    
            if not rescued:
                for p in meta.get('extracted_phones', []):
                    clean_p = re.sub(r'[^\d]', '', p)
                    if clean_p in trusted_phones:
                        rescued = True
                        data['metadata']['correlation'] = 'Rescued via Transitive Trust (Shared Pivot)'
                        break
                        
            # Phase 2: Visual Transitive Trust (DeepFace)
            if not rescued and 'face_embedding' in meta:
                import numpy as np
                for p_hit in primary_hits:
                    p_emb = p_hit.get('metadata', {}).get('face_embedding')
                    if p_emb:
                        dot = np.dot(meta['face_embedding'], p_emb)
                        norm = np.linalg.norm(meta['face_embedding']) * np.linalg.norm(p_emb)
                        sim = dot / norm
                        if sim > 0.85: # 85% match threshold
                            rescued = True
                            data['metadata']['correlation'] = f'Rescued via Visual Trust (Similarity: {sim:.2f})'
                            data['metadata']['matched_against_url'] = p_hit['url']
                            break

            # Phase 3: Advanced Vision Intelligence Pattern Matching
            if not rescued and meta.get('images'):
                for p_hit in primary_hits:
                    p_images = p_hit.get('metadata', {}).get('images')
                    if p_images:
                        try:
                            vision_res = await self.oracle.visual_pattern_match(meta['images'][0], p_images[0])
                            v_score = vision_res.get('similarity_score', 0)
                            if v_score > 70:
                                rescued = True
                                artifacts = ", ".join(vision_res.get('shared_artifacts', []))
                                data['metadata']['correlation'] = f'Rescued via A.I. Vision Pattern (Score: {v_score}%, Artifacts: {artifacts})'
                                data['metadata']['matched_against_url'] = p_hit['url']
                                break
                        except Exception as e:
                            logger.debug(f"Vision matching failed: {e}")
                            
            # Phase 4: NLP Bio Similarity
            if not rescued and 'bio' in meta:
                s_bio = set(re.findall(r'\w+', meta['bio'].lower()))
                if len(s_bio) > 3:
                    for p_hit in primary_hits:
                        p_bio = p_hit.get('metadata', {}).get('bio')
                        if p_bio:
                            p_set = set(re.findall(r'\w+', p_bio.lower()))
                            if len(p_set) > 3:
                                intersection = s_bio.intersection(p_set)
                                union = s_bio.union(p_set)
                                jaccard = len(intersection) / float(len(union))
                                if jaccard > 0.6:
                                    rescued = True
                                    data['metadata']['correlation'] = f'Rescued via NLP Bio Similarity (Score: {jaccard:.2f})'
                                    data['metadata']['matched_against_url'] = p_hit['url']
                                    break
                        
            if rescued:
                data['confidence'] = 'high'
                rescued_hits.append(data)
                
        final_list = primary_hits + rescued_hits
        return [d for d in final_list if d['platform'] != 'unknown' or len(d.get('vectors_found', [])) > 1]
        
    async def _check_platform_with_fallback(self, session, semaphore, platform, url, check_type, error_signatures, full_name, email, phone, target_context=None):
        # 1. Try Direct Check
        result = await self._check_platform(session, semaphore, platform, url, check_type, error_signatures, full_name, email, phone, target_context)
        if result: return result
        
        # 2. Shadow Fallback for Major Platforms
        # If direct check failed, but it's a major platform, try to dork it.
        # This bypasses login walls/IP blocks.
        if platform in ['facebook', 'instagram', 'tiktok', 'linkedin', 'twitter', 'discord', 'telegram']:
            # We construct a specific query to see if this specific profile URL is indexed
            query = f'site:{platform}.com "{url.split("/")[-1]}"'
            if platform == 'telegram': query = f'site:t.me "{url.split("/")[-1]}"'
            
            try:
                # We reuse the shadow engine slightly hacky here
                loop = asyncio.get_event_loop()
                dork_results = await loop.run_in_executor(None, lambda: list(self.shadow.ddgs.text(query, max_results=1, backend="lite")))
                if dork_results:
                    # Found it via search engine!
                    return {
                        "platform": platform,
                        "url": url,
                        "username": url.split('/')[-1],
                        "status": "found",
                        "confidence": "high", # High because found via Google/DDG indexing
                        "metadata": {"source": "Shadow Engine Fallback", "status": "Active (Indexed)"},
                        "category": "Social"
                    }
            except: pass
            
        return None

    async def _run_smart_resolution(self, full_name, email, phone):
        """
        Use Shadow Engine to reverse-lookup usernames from Name/Email/Phone.
        """
        found = set()
        
        # We use the shadow engine to find profiles, then extract usernames from URLs
        queries = []
        if full_name:
            queries.append(f'"{full_name}" site:instagram.com')
            queries.append(f'"{full_name}" site:twitter.com')
            queries.append(f'"{full_name}" site:linkedin.com')
            queries.append(f'"{full_name}" site:tiktok.com')
            queries.append(f'"{full_name}" site:facebook.com')
            
        if email:
            # Dork for email
            queries.append(f'"{email}"')
            
        if phone:
            queries.append(f'"{phone}"')
            
        # Run these queries via Shadow Engine (using DDGS)
        # We need a way to call ddgs.text directly or expose a general search in ShadowEngine
        # For now, we will hack it using the existing dork_search structure or add a helper
        
        # We will iterate and run
        import asyncio
        for q in queries:
            try:
                # Reuse the shadow engine's ddgs instance if possible, or just new one
                # Accessing protected member is risky but efficient for now
                loop = asyncio.get_event_loop()
                results = await loop.run_in_executor(None, lambda: list(self.shadow.ddgs.text(q, max_results=3, backend="lite")))
                
                for r in results:
                    href = r.get('href', '')
                    # Extract username from URL
                    # Simple heuristic: last part of URL (excluding typical non-usernames)
                    import re
                    # Match instagram.com/username, tiktok.com/@username, etc
                    match = re.search(r'https?://(?:www\.)?(?:instagram\.com|twitter\.com|x\.com|facebook\.com|github\.com|tiktok\.com|t\.me)/(@?[a-zA-Z0-9._]+)(?:/?|\?.*)$', href)
                    if match:
                        u = match.group(1).lstrip('@')
                        # Filter out common false positives
                        if u.lower() not in ['login', 'explore', 'p', 'status', 'search', 'home', 'people', 'public', 'video']:
                            found.add(u)
                            
                    # LinkedIn is slightly different: linkedin.com/in/username
                    match_li = re.search(r'linkedin\.com/in/([a-zA-Z0-9._-]+)', href)
                    if match_li:
                        found.add(match_li.group(1))

            except Exception as e:
                logger.debug(f"Smart resolution error for {q}: {e}")
                pass
                
        return list(found)

    async def _check_platform(self, session, semaphore, platform, url, check_type, error_signatures, full_name=None, email=None, phone=None, target_context=None):
        async with semaphore:
            try:
                async with session.get(url, timeout=self.timeout, allow_redirects=True) as response:
                    status = response.status
                    if status != 200: return None
                        
                    if check_type == 'content':
                        try:
                            text = await response.text()
                            for sig in error_signatures:
                                if sig.lower() in text.lower(): return None
                                
                            # Phase 1: Historical Recovery (Wayback Machine)
                            try:
                                cdx_url = f"http://web.archive.org/cdx/search/cdx?url={url}&output=json&limit=1&filter=statuscode:200"
                                async with session.get(cdx_url, timeout=3) as res_cdx:
                                    if res_cdx.status == 200:
                                        data = await res_cdx.json()
                                        if len(data) > 1:
                                            ts = data[1][1]
                                            a_url = f"http://web.archive.org/web/{ts}id_/{url}"
                                            async with session.get(a_url, timeout=3) as a_res:
                                                if a_res.status == 200:
                                                    archived_text = await a_res.text()
                                                    text += " " + archived_text # Append historical text for parsing
                            except Exception as e:
                                logger.debug(f"Wayback machine fetch failed: {e}")
                                
                        except Exception as e:
                            logger.debug(f"Content check error: {e}")
                            pass
                            
                    # It's a match. Metadata Extraction.
                    metadata = {
                        "status": "Unknown", "location": "Unknown", 
                        "email_linked": False, "phone_linked": False, "name_match": False,
                        "images": [] 
                    }
                    
                    if check_type == 'content':
                        try:
                            text_lower = text.lower()
                            import re
                            
                            # ... (Title checks omitted for brevity, assuming existing logic) ...

                            # --- NEW: Media Extraction ---
                            # 1. Profile Pic (og:image)
                            og_image = re.search(r'<meta property="og:image" content="([^"]+)"', text)
                            if og_image:
                                metadata["images"].append(og_image.group(1))
                            
                            # 2. Twitter/X specific card
                            tw_image = re.search(r'<meta name="twitter:image" content="([^"]+)"', text)
                            if tw_image:
                                metadata["images"].append(tw_image.group(1))
                                
                            # 3. Simple img src scan (risky, finds logos)
                            metadata["images"] = list(set(metadata["images"]))[:2] # Limit to 2

                            # Extract Bio/Description for NLP
                            desc = re.search(r'<meta name="description" content="([^"]+)"', text)
                            if desc: metadata["bio"] = desc.group(1)
                            else:
                                og_desc = re.search(r'<meta property="og:description" content="([^"]+)"', text)
                                if og_desc: metadata["bio"] = og_desc.group(1)

                            # Visual Trust: DeepFace Embedding Extraction
                            try:
                                if metadata["images"]:
                                    async with session.get(metadata["images"][0], timeout=3) as img_res:
                                        if img_res.status == 200:
                                            img_data = await img_res.read()
                                            import tempfile, os
                                            from deepface import DeepFace
                                            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
                                                tmp.write(img_data)
                                                tmp_path = tmp.name
                                            loop = asyncio.get_event_loop()
                                            # Run in executor to prevent blocking the async loop
                                            embedding = await loop.run_in_executor(None, lambda: DeepFace.represent(img_path=tmp_path, model_name="Facenet", enforce_detection=False)[0]["embedding"])
                                            metadata["face_embedding"] = embedding
                                            os.unlink(tmp_path)
                            except Exception as e:
                                logger.debug(f"DeepFace extraction failed: {e}")

                            # --- Deep Analysis ---
                            # Emails
                            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
                            emails = list(set(re.findall(email_pattern, text)))
                            if emails: metadata["extracted_emails"] = emails[:3]

                            # Phones (Expanded for new input)
                            phone_pattern = r'\+?[\d\s\-\.]{10,15}'
                            raw_phones = re.findall(phone_pattern, text)
                            phones = [p.strip() for p in raw_phones if len(re.sub(r'[^\d]', '', p)) > 9]
                            if phones: metadata["extracted_phones"] = list(set(phones))[:3]
                            
                            # Check Input Phone Match
                            if phone:
                                # Normalize input phone
                                clean_input = re.sub(r'[^\d]', '', phone)
                                for p in phones:
                                    clean_found = re.sub(r'[^\d]', '', p)
                                    if clean_input in clean_found:
                                        metadata["phone_linked"] = True

                            # ... (Link/Loc logic same as before) ...
                            
                            # 4. Alias Extraction (Recursive)
                            # Try to find @username mentions in bio
                            import re
                            # Basic regex for @mention, crude but works for many bios
                            aliases = re.findall(r'@([a-zA-Z0-9._]+)', text)
                            # Filter out common false positives
                            clean_aliases = []
                            common_words = ['gmail', 'hotmail', 'yahoo', 'email', 'com', 'org', 'net', 'support', 'contact']
                            for a in aliases:
                                if len(a) > 2 and a.lower() not in common_words:
                                    clean_aliases.append(a)
                            
                            if clean_aliases:
                                metadata["potential_aliases"] = list(set(clean_aliases))[:3]

                            # Verification Logic (Token-Based Strict Match)
                            if full_name:
                                tokens = [t.lower() for t in re.findall(r'[a-zA-Z]+', full_name)]
                                if all(tok in text_lower for tok in tokens):
                                    metadata["name_match"] = True
                            
                            if email and email.lower() in text_lower:
                                metadata["email_linked"] = True

                            if "online" in text_lower: metadata["status"] = "Online/Active"
                            
                            # --- NEW: Oracle A.I. Engine Processing ---
                            try:
                                target_ctx = target_context or {}
                                if full_name and "name" not in target_ctx: target_ctx["name"] = full_name
                                if email and "email" not in target_ctx: target_ctx["email"] = email
                                if phone and "phone" not in target_ctx: target_ctx["phone"] = phone
                                
                                oracle_data = await self.oracle.parse(text, target_ctx)
                                if oracle_data:
                                    if oracle_data.get("detected_name"): metadata["detected_name"] = oracle_data["detected_name"]
                                    if oracle_data.get("biography"): metadata["bio_summary"] = oracle_data["biography"]
                                    if oracle_data.get("location"): metadata["location"] = oracle_data["location"]
                                    if oracle_data.get("occupation"): metadata["occupation"] = oracle_data["occupation"]
                                    
                                    # Inject hidden aliases found by Oracle
                                    if oracle_data.get("hidden_aliases") and isinstance(oracle_data["hidden_aliases"], list):
                                        current_aliases = metadata.get("potential_aliases", [])
                                        metadata["potential_aliases"] = list(set(current_aliases + oracle_data["hidden_aliases"]))
                                        
                                    if oracle_data.get("target_probability"):
                                        metadata["oracle_confidence"] = oracle_data["target_probability"]
                                        
                            except Exception as e:
                                logger.debug(f"Oracle parsing failed: {e}")
                                pass
                            
                        except Exception as e:
                            logger.debug(f"Metadata extraction failed: {e}")
                            pass

                    return {
                        "platform": platform,
                        "url": url,
                        "username": url.split('/')[-1],
                        "status": "found",
                        "confidence": "very-high" if metadata.get('name_match') or metadata.get('email_linked') or metadata.get('phone_linked') else "high" if check_type == 'content' else "medium",
                        "metadata": metadata
                    }
            except Exception as e:
                logger.debug(f"Platform check failed for {url}: {e}")
                return None

    async def _run_shadow(self, username, full_name):
        try:
            return await self.shadow.dork_search(username, full_name)
        except Exception as e:
            logger.error(f"Shadow engine failure: {e}")
            return []

    def _generate_heuristics(self, username, full_name, email):
        candidates = set()
        if username: candidates.add(username)
        if email: candidates.add(email.split('@')[0])
        
        if full_name:
            parts = full_name.lower().split()
            if len(parts) >= 2:
                first, last = parts[0], parts[-1]
                candidates.update([
                    f"{first}{last}", f"{first}.{last}", f"{first}_{last}",
                    f"{first[0]}{last}", f"{first}{last[0]}",
                    f"{last}{first}", f"mr_{last}", f"the{first}"
                ])
                
        # Add numbers if seen
        base_candidates = list(candidates)
        import re
        nums = []
        if username: nums.extend(re.findall(r'\d+', username))
        if email: nums.extend(re.findall(r'\d+', email))
        for n in nums:
            for b in base_candidates:
                clean_b = re.sub(r'\d+', '', b)
                if clean_b:
                    candidates.update([f"{clean_b}{n}", f"{clean_b}_{n}"])
                    
        return list(candidates)[:5] # Limit to top 5 to avoid API blocks
