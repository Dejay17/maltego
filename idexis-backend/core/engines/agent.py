import os
import json
import asyncio
import logging
from openai import AsyncOpenAI
from dotenv import load_dotenv
from core.engines.shadow import ShadowRecon
from core.engines.oracle import OracleDataParser

logger = logging.getLogger(__name__)
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env')
load_dotenv(dotenv_path=env_path)

class AgenticInvestigator:
    """
    IDEXIS Autonomous OSINT Agent Engine (ReAct Architecture)
    Drives a multi-hop investigation loop, autonomously utilizing tools.
    """
    def __init__(self, model="google/gemma-4-31b-it"):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.model = model
        if self.api_key:
            self.client = AsyncOpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=self.api_key,
            )
        else:
            self.client = None
            
        self.shadow = ShadowRecon()
        self.oracle = OracleDataParser(model=model)
        
        # Tools definitions for the LLM
        self.system_prompt = '''
You are the IDEXIS Autonomous Intelligence Agent. You act as an elite digital profiler.
You are given TARGET CONTEXT (initial details) and INITIAL CLUES (data extracted from early scraping).
Your goal is to autonomously dig deeper to find hidden social profiles, verified workplaces, emails, phone numbers, and data breaches.

You must operate in a Thought -> Action loop.
You have access to the following tools:
1. `search_shadow`: Input: {"query": "search term"}. Executes a deep web search and returns 5 snippets. Use this to find new profiles or search for an email/username.
2. `deep_scrape`: Input: {"url": "https://..."}. Fetches the webpage and runs the Oracle parser to extract detailed entities (emails, exact names, bios). ONLY scrape URLs that seem highly relevant to save time.
3. `add_verified_node`: Input: {"url": "...", "platform": "...", "rationale": "...", "confidence": "high"}. Call this to officially add a highly verified, important lead to the intelligence graph.
4. `finish`: Input: {"summary": "what you found"}. Call this when you have exhausted all logical leads or hit a dead end.

OUTPUT FORMAT (You must respond ONLY in strict JSON matching this schema):
{
    "thought": "Your internal reasoning for what you are doing next and why.",
    "action": "<one of: search_shadow, deep_scrape, add_verified_node, finish>",
    "action_input": {
        // the JSON object required for the chosen action
    }
}
'''

    async def _execute_tool(self, action: str, action_input: dict, target_context: dict) -> str:
        try:
            if action == "search_shadow":
                query = action_input.get("query", "")
                if not query: return "Error: query missing."
                logger.info(f"[AGENT] Action: search_shadow -> '{query}'")
                results = await self.shadow.search_text(query, num_results=5)
                # Format clearly for the LLM to read
                output = ""
                for i, r in enumerate(results):
                    output += f"[{i+1}] URL: {r.get('url')}\nTitle: {r.get('title')}\nSnippet: {r.get('body')}\n\n"
                return output if output else "No search results found."

            elif action == "deep_scrape":
                url = action_input.get("url", "")
                if not url: return "Error: url missing."
                logger.info(f"[AGENT] Action: deep_scrape -> '{url}'")
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, timeout=10, allow_redirects=True) as response:
                        if response.status != 200:
                            return f"Failed to scrape. HTTP Status {response.status}."
                        text = await response.text()
                        # Use Oracle to parse the huge text
                        parsed = await self.oracle.parse(text, target_context)
                        return f"Scraped and Parsed Intel:\n{json.dumps(parsed, indent=2)}"

            elif action == "add_verified_node":
                logger.info(f"[AGENT] Action: add_verified_node -> {action_input.get('url')}")
                return "SUCCESS: Node successfully added to graph."
                
            else:
                return f"Error: Unknown action '{action}'"
                
        except Exception as e:
            logger.error(f"[AGENT] Tool execution error: {e}")
            return f"Error executing tool: {str(e)}"

    async def run_loop(self, target_context: dict, initial_clues: list, max_steps: int = 6) -> list:
        """
        Executes the autonomous reasoning loop. Returns a list of verified nodes added by the agent.
        """
        if not self.client:
            logger.warning("[AGENT] Offline. OPENROUTER_API_KEY missing.")
            return []
            
        logger.info("[AGENT] Starting Autonomous Loop...")
        verified_nodes = []
        
        # Format the memory/conversation
        messages = [
            {"role": "system", "content": self.system_prompt.strip()}
        ]
        
        # Initial user prompt setting the stage
        init_prompt = f"""
TARGET CONTEXT:
{json.dumps(target_context, indent=2)}

INITIAL CLUES DISCOVERED:
{json.dumps(initial_clues, indent=2)}

Begin your investigation. What tool will you use first? Remember to strictly use JSON.
"""
        messages.append({"role": "user", "content": init_prompt})
        
        for step in range(max_steps):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    temperature=0.2
                )
                
                content = response.choices[0].message.content
                # Sometimes models output backticks. Clean it.
                if content.startswith("```json"): content = content[7:-3]
                elif content.startswith("```"): content = content[3:-3]
                
                agent_resp = json.loads(content)
                thought = agent_resp.get("thought", "")
                action = agent_resp.get("action", "")
                action_input = agent_resp.get("action_input", {})
                
                logger.info(f"[AGENT] Step {step+1} Thought: {thought}")
                
                messages.append({"role": "assistant", "content": json.dumps(agent_resp)})
                
                if action == "finish":
                    logger.info("[AGENT] Investigation concluded autonomously.")
                    break
                    
                if action == "add_verified_node":
                    # Store it for the final output
                    platform = action_input.get('platform', 'unknown')
                    verified_nodes.append({
                        "platform": platform,
                        "url": action_input.get('url'),
                        "username": None, # Could be parsed from URL if needed
                        "status": "found",
                        "confidence": action_input.get('confidence', 'high'),
                        "metadata": {
                            "source": "Autonomous A.I. Agent",
                            "correlation": f"A.I. Investigator: {action_input.get('rationale', 'Added via logic.')}"
                        },
                        "category": "Domain" if platform == 'unknown' else "Social"
                    })
                    
                # Execute tool and get observation
                observation = await self._execute_tool(action, action_input, target_context)
                
                messages.append({
                    "role": "user", 
                    "content": f"OBSERVATION from {action}:\n{observation}\n\nWhat is your next thought and action?"
                })
                
            except Exception as e:
                logger.error(f"[AGENT] Loop error at step {step}: {e}")
                messages.append({"role": "user", "content": "ERROR parsing JSON or executing action. Ensure strict JSON output and try again."})
                
        return verified_nodes
