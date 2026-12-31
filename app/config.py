import os
DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./data.db")
# Render/Heroku style postgres:// fix
if DATABASE_URL.startswith("postgres://"): DATABASE_URL=DATABASE_URL.replace("postgres://","postgresql+psycopg://",1)
elif DATABASE_URL.startswith("postgresql://"): DATABASE_URL=DATABASE_URL.replace("postgresql://","postgresql+psycopg://",1)
SHEET_ID=os.getenv("GOOGLE_SHEET_ID","")
SHEET_NAME=os.getenv("GOOGLE_SHEET_NAME","Sheet1")
GOOGLE_CREDS_JSON=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON","")  # raw JSON or base64
LLM_API_KEY=os.getenv("LLM_API_KEY","")
LLM_BASE_URL=os.getenv("LLM_BASE_URL","https://api.groq.com/openai/v1")
LLM_MODEL=os.getenv("LLM_MODEL","llama-3.3-70b-versatile")
POLL_SECONDS=int(os.getenv("POLL_SECONDS","300"))
TRIGGER_TOKEN=os.getenv("TRIGGER_TOKEN","")
