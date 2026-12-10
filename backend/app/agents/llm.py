
from langchain_groq import ChatGroq

from backend.app.core.config import settings


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0,
    groq_api_key=settings.groq_api_key,
)
