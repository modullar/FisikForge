#!/bin/sh
# Container start: build memory, then serve. A failed load still serves a page that says so.
python app.py load || echo "memory load failed, check LLM_API_KEY"
exec streamlit run ui.py --server.address 0.0.0.0 --server.port "${PORT:-8501}"
