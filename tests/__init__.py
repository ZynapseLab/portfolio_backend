"""Desde un directorio vacío, ejecutar con Python 3.12 y las dependencias del proyecto.

cd $(mktemp -d) && env -i PATH=/usr/bin:/bin HOME=/tmp PYTHONDONTWRITEBYTECODE=1 JWT_SECRET=test OPENROUTER_API_KEY=test /tmp/chatbot-impl.ZtOcJC/venv/bin/python -m unittest discover -s /home/jon/Documentos/Github/portfolio_backend/tests -t /home/jon/Documentos/Github/portfolio_backend
"""
