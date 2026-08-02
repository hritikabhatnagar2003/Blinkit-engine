import sys
from pathlib import Path

# Ensure project root is in sys.path for Vercel Serverless environment
ROOT_DIR = Path(__file__).parent.parent.resolve()
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from dashboard.app import app as dash_app

# Vercel Python runtime requires 'app' or 'handler' to be WSGI callable
app = dash_app.server
