from flask import Blueprint

# This file is just to expose the blueprint created in core.py 
# In a larger app, we'd split them properly. For now, we import from core.
from app.routes.core import api_bp
