import os
import json
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Explicitly load from IDEXIS root
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env')
load_dotenv(dotenv_path=env_path)

class OracleDataParser:
    """
    IDEXIS Oracle Engine
    Uses an LLM (via OpenRouter) to parse raw HTML/Text into structured intelligence.
    """
    def __init__(self, model="google/gemma-4-31b-it"):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            print("[ORACLE WARNING] OPENROUTER_API_KEY is not set.")
            self.client = None
            return
            
        self.model = model
        self.client = AsyncOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key,
        )
        
    async def parse(self, raw_text: str, target_context: dict = None) -> dict:
        """
        Parses raw text and returns a strict JSON dictionary.
        target_context: dict containing known info about target (e.g. name) to help the model gauge probability.
        """
        if not self.client:
            return {}
            
        # Truncate to ~6000 characters to save tokens and speed up inference
        truncated_text = raw_text[:6000]
        
        system_prompt = '''
You are the IDEXIS A.I. Oracle, a military-grade OSINT analyst.
Your job is to read raw text scraped from a webpage and extract structured intelligence.
Ignore standard website boilerplate (e.g., "Forgot password", "Sign Up", "Cookie Policy").
Return ONLY a valid JSON object matching this exact schema. If a field is not found, use null or an empty array.

{
    "detected_name": "The real name of the person (null if not found)",
    "biography": "A cleaned, contextual summary of the person's bio/about section (null if none)",
    "location": "Physical location (city, state, country) (null if none)",
    "occupation": "Job title, company, or educational institution (null if none)",
    "hidden_aliases": ["array", "of", "other", "usernames", "or", "emails", "found", "in", "text"],
    "target_probability": <integer 0-100 representing % likelihood this profile belongs to a real person and not spam>
}
'''
        
        user_prompt = f"Target Context (if any): {json.dumps(target_context or {})}\n\nRAW SCRAPED TEXT:\n{truncated_text}"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt.strip()},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            print(f"[ORACLE ERROR] Parsing failed: {e}")
            return {}

    async def fuzzy_match_aliases(self, identifiers: list) -> dict:
        """
        Uses the LLM to cluster related usernames and emails.
        """
        if not self.client or not identifiers or len(identifiers) < 2:
            return {"clusters": []}
            
        system_prompt = '''
You are the IDEXIS A.I. Oracle. Your job is to analyze a list of usernames, emails, and handles, and cluster them based on phonetic similarity, linguistic patterns, structural conventions (e.g., first.last), and numeric similarities.
Return ONLY a valid JSON object matching this schema:
{
    "clusters": [
        {
            "aliases": ["list of strings from the input that are highly likely the same person"],
            "confidence": <integer 0-100 representing confidence they belong to one person>
        }
    ]
}
'''
        user_prompt = f"IDENTIFIERS TO ANALYZE:\n{json.dumps(identifiers)}"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt.strip()},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"[ORACLE ERROR] Fuzzy match failed: {e}")
            return {"clusters": []}

    async def visual_pattern_match(self, img_url1: str, img_url2: str) -> dict:
        """
        Uses Multimodal Vision to compare two images for environmental/pattern similarity.
        """
        if not self.client or not img_url1 or not img_url2:
            return {"similarity_score": 0}
            
        system_prompt = '''
You are the IDEXIS Vision Intelligence Engine. Analyze the two provided images. Look beyond facial recognition.
Focus on environmental artifacts: background locations, unique clothing, pets, jewelry, or lighting patterns.
Return a JSON object:
{
    "similarity_score": <0-100 score of how likely these are from the same person or environment>,
    "shared_artifacts": ["list of matching objects or patterns"]
}
'''
        user_prompt = "Compare these two images."
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt.strip()},
                    {
                        "role": "user", 
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {"type": "image_url", "image_url": {"url": img_url1}},
                            {"type": "image_url", "image_url": {"url": img_url2}}
                        ]
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"[ORACLE ERROR] Vision match failed: {e}")
            return {"similarity_score": 0}

    async def generate_linkage_rationale(self, profiles: list) -> dict:
        """
        Uses the LLM to holistically analyze a group of clustered profiles and output a detailed forensic explanation.
        """
        if not self.client or not profiles or len(profiles) < 2:
            return {"rationale": ""}
            
        system_prompt = '''
You are the IDEXIS Forensic OSINT Analyst. You have been provided a JSON array of social profiles and intelligence traces that belong to the same person.
Your task is to write a highly detailed, 2-4 sentence forensic explanation of WHY these profiles are linked.
Look for shared workplaces, schools, cross-referenced usernames, shared email pivots, and verification traces.
DO NOT mention probabilities or percentages. Write it as a conclusive forensic finding.

Return a JSON object:
{
    "rationale": "The detailed forensic explanation paragraph."
}
'''
        # Strip out massive raw text or embeddings to save tokens, only keep metadata
        clean_profiles = []
        for p in profiles:
            meta = p.get("metadata", {})
            clean_profiles.append({
                "platform": p.get("platform"),
                "username": p.get("username"),
                "detected_name": meta.get("detected_name"),
                "bio_summary": meta.get("bio_summary"),
                "occupation": meta.get("occupation"),
                "location": meta.get("location"),
                "verification_traces": meta.get("verification_traces", []),
                "correlation_rule_triggered": meta.get("correlation", "")
            })

        user_prompt = f"PROFILES TO ANALYZE:\n{json.dumps(clean_profiles)}"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt.strip()},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.2
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"[ORACLE ERROR] Holistic rationale failed: {e}")
            return {"rationale": "Linked via IDEXIS automated correlation algorithms."}

    async def evaluate_pivot_relevance(self, trace: dict, target_context: dict) -> dict:
        """
        Uses the LLM to evaluate if a secondary search trace (e.g. Google search result snippet) 
        genuinely belongs to the target based on the known context.
        """
        if not self.client or not trace:
            return {"is_relevant": False, "relevance_score": 0, "reason": "No trace provided or LLM offline."}
            
        system_prompt = '''
You are the IDEXIS A.I. Profiler. You are evaluating a potential "lead" (a search result trace) 
to determine if it belongs to the target of an investigation.

You will receive the TARGET CONTEXT (what we know about the person) and the TRACE (the search result URL, title, and snippet).
Analyze the text. Does this trace provide a strong, logical connection to the target? 
Be strict. Ignore generic matches (e.g., just sharing a common first name without matching the occupation/location).

Return a JSON object:
{
    "is_relevant": <boolean true or false>,
    "relevance_score": <integer 0-100 indicating confidence>,
    "reason": "A 1-2 sentence explanation of your decision (e.g. 'This ResearchGate profile explicitly lists Audrey Asante as a lecturer at University of Mines and Technology.')"
}
'''
        user_prompt = f"TARGET CONTEXT:\n{json.dumps(target_context or {})}\n\nTRACE TO EVALUATE:\n{json.dumps(trace)}"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt.strip()},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"[ORACLE ERROR] Pivot evaluation failed: {e}")
            return {"is_relevant": False, "relevance_score": 0, "reason": "A.I. evaluation failed."}
