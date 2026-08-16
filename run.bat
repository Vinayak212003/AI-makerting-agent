@echo off
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
if not exist .env (copy .env.example .env)
python -m app.main check
python -m app.main ui
