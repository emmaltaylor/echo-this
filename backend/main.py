"""Entry point:  uvicorn backend.main:app --reload   then open http://127.0.0.1:8000

To use the real music APIs, replace DemoProvider below with the real provider (Person A's work).
"""

from backend.app import create_app
from backend.providers.demo import DemoProvider

app = create_app(DemoProvider())
