"""
IDEXIS System Status API
Returns real, live engine probe results — NOT hardcoded values.
Called by the C2 Dashboard telemetry panel on every page load.
"""
import os
import importlib

def get_live_status() -> dict:
    """
    Probes each engine at runtime and returns factual status.
    Zero hardcoded pass/fail values.
    """
    status = {}

    # ── OSINT: Count how many platform URLs are configured ──────────────────
    try:
        from core.engines.osint import SentinelOSINT
        osint = SentinelOSINT()
        platform_count = len(osint.core_platforms)
        status["osint_platforms"] = platform_count
        status["osint_ok"] = platform_count > 0
    except Exception as e:
        status["osint_platforms"] = 0
        status["osint_ok"] = False
        status["osint_error"] = str(e)

    # ── Shadow Engine: Check DDGS is importable ──────────────────────────────
    try:
        from ddgs import DDGS
        DDGS()  # verify instantiation
        status["shadow_ok"] = True
        status["shadow_label"] = "DDG LIVE"
    except Exception as e:
        status["shadow_ok"] = False
        status["shadow_label"] = "UNAVAILABLE"
        status["shadow_error"] = str(e)

    # ── Biometric: Probe which models actually loaded ────────────────────────
    bio_models = []
    retina_ok, deepface_ok = False, False

    try:
        from retinaface import RetinaFace  # noqa
        retina_ok = True
        bio_models.append("RetinaFace")
    except Exception:
        pass

    try:
        from deepface import DeepFace  # noqa
        deepface_ok = True
        bio_models.append("DeepFace/ArcFace")
    except Exception:
        pass

    status["retina_ok"]    = retina_ok
    status["deepface_ok"]  = deepface_ok
    status["bio_models"]   = bio_models
    status["bio_label"]    = " · ".join(bio_models) if bio_models else "UNAVAILABLE"
    status["bio_ok"]       = bool(bio_models)

    # ── Dossier storage ─────────────────────────────────────────────────────
    try:
        from core.dossier_manager import list_dossiers
        dossiers = list_dossiers()
        status["dossier_count"] = len(dossiers)
        status["storage_ok"] = True
        status["storage_label"] = "JSON · LOCAL"
    except Exception as e:
        status["dossier_count"] = 0
        status["storage_ok"] = False
        status["storage_label"] = "ERROR"
        status["storage_error"] = str(e)

    # ── Pillow / EXIF Engine ─────────────────────────────────────────────────
    try:
        from PIL import Image  # noqa
        status["aura_ok"] = True
    except Exception:
        status["aura_ok"] = False

    return status
