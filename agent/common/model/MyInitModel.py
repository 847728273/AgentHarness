import httpx
from langchain_openai import ChatOpenAI


def initLLM():
    llm = ChatOpenAI(
        model="deepseek-flash",
        base_url="https://api.deepseek.com",
        api_key="sk-08d628ade67c493b9d18c4951298af8e",
        temperature=1.0,
        timeout=httpx.Timeout(connect=10.0, read=180.0, write=30.0, pool=10.0),
        max_retries=3
    )
    return llm