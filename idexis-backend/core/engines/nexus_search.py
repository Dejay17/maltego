import asyncio
import logging
from typing import Dict, List, Any, Optional
from core.engines.osint import SentinelOSINT
from core.engines.facial import IrisBiometricCore

logger = logging.getLogger(__name__)

class NexusSearchEngine:
    """
    IDEXIS MVP Unified Intelligence Engine.
    Orchestrates OSINT and Visual/Biometric Vectors.
    """
    
    def __init__(self):
        self.osint_engine = SentinelOSINT(timeout=15)
        self.biometric_engine = IrisBiometricCore()

    async def execute_discovery(self, query_data: Dict[str, Any], status_callback=None) -> Dict[str, Any]:
        """
        Fused Acquisition: Execute OSINT and local Biometrics.
        """
        if status_callback: status_callback("[NEXUS] Synchronizing sensors...")
        
        tasks = []
        
        # 1. OSINT Task
        if any(query_data.get(k) for k in ["username", "full_name", "email", "phone"]):
            tasks.append(self._run_osint(query_data, status_callback))
            
        # 2. RIS / Biometric Task
        if query_data.get("image_path") or query_data.get("image_url"):
            tasks.append(self._run_ris(query_data, status_callback))
            
        if not tasks:
            if status_callback: status_callback("[NEXUS] ERROR: No valid inputs provided.")
            return {"profiles": [], "biometrics": [], "error": "No input provided"}

        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        fused_data = self._fuse_findings(results, query_data, status_callback)
        
        if status_callback: status_callback("[NEXUS] Discovery Cycle Complete.")
        
        return fused_data

    async def _run_osint(self, query_data: Dict[str, Any], callback) -> List[Dict[str, Any]]:
        """Sentinel OSINT Vector."""
        try:
            return await self.osint_engine.discover(
                username=query_data.get("username"),
                full_name=query_data.get("full_name"),
                email=query_data.get("email"),
                phone=query_data.get("phone"),
                status_callback=callback
            )
        except Exception as e:
            logger.error(f"OSINT Vector Failure: {e}")
            if callback: callback(f"[!] OSINT Error: {str(e)}")
            return []

    async def _run_ris(self, query_data: Dict[str, Any], callback) -> List[Dict[str, Any]]:
        """Nexus Biometric Search Vector."""
        image_path = query_data.get("image_path")
        
        if not image_path: return []
        
        if callback: callback("[NEXUS] Biometric Vector engaged. Scanning image...")
        
        try:
            # Analyze local image using DeepFace/RetinaFace
            res = self.biometric_engine.analyze(image_path)
            
            if res.get('status') == 'success' and res.get('faces_found', 0) > 0:
                if callback: callback(f"[NEXUS] Biometric success. {res['faces_found']} face(s) identified.")
                
                findings = []
                for face in res.get('faces', []):
                    findings.append({
                        "platform": "biometric_trace",
                        "url": image_path,
                        "confidence": "high",
                        "metadata": {
                            "age": face.get('age', 'Unknown'),
                            "gender": face.get('gender', 'Unknown'),
                            "emotion": face.get('emotion', 'Unknown'),
                            "box": face.get('box', {})
                        }
                    })
                return findings
            elif callback:
                callback("[NEXUS] No faces detected in image.")
                
        except Exception as e:
            logger.error(f"Biometric Vector Failure: {e}")
            if callback: callback(f"[!] Biometric Error: {str(e)}")
            
        return []

    def _fuse_findings(self, raw_results: List[Any], query_data: Dict[str, Any], callback) -> Dict[str, Any]:
        """Intelligence Fusion."""
        if callback: callback("[NEXUS] Initializing Intelligence Fusion...")
        
        fused = {"profiles": [], "biometrics": []}
        
        for idx, sector in enumerate(raw_results):
            if isinstance(sector, list):
                for item in sector:
                    if isinstance(item, dict):
                        if item.get("platform") == "biometric_trace":
                            fused["biometrics"].append(item)
                        else:
                            fused["profiles"].append(item)
            elif isinstance(sector, Exception):
                logger.warning(f"Sector failed: {sector}")
                
        # Confidence logic...
        for p in fused["profiles"]:
            # If biometric match happened, boost confidence?
            # In MVP, we just deliver facts.
            pass
            
        return fused

    async def close(self):
        pass
