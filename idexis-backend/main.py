import os
from app import create_app
from core.logger import setup_logging

# IDEXIS MVP - Universal Entry Point

setup_logging()
app = create_app()

if __name__ == '__main__':
    # Optimization: Disable oneDNN for stability on some systems
    os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
    os.environ['TF_USE_LEGACY_KERAS'] = '1'
    
    # Deployment Parameters
    port = int(os.environ.get('IDEXIS_PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    print("\n[==============================================] ")
    print("[ IDEXIS MVP CORE ] INITIALIZATION SEQUENCE STARTED")
    print("[==============================================] ")
    print(f"[SYSTEM] TACTICAL OSINT SERVER LISTENING ON PORT {port}")
    print("[STATUS] CORE ENGINES SYNCHRONIZED AND READY.\n")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
