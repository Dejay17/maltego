from flask import Flask
from flask_cors import CORS

def create_app():
    app = Flask(__name__)
    CORS(app)
    
    import os
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'idexis-mvp-secret-key')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16 MB max for images
    
    # Register Blueprints
    from app.routes.core import core_bp, api_bp
    app.register_blueprint(core_bp)
    app.register_blueprint(api_bp, url_prefix='/api')
    
    return app
