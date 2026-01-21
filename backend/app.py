from typing import List, Optional
from fastapi import FastAPI
from pydantic import BaseModel
from pymongo import MongoClient
from datetime import datetime
import os
import requests

app = FastAPI()

client = MongoClient(os.environ["MONGO_URI"])
db = client.chatbot
conversations = db.conversations


class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat")
def chat(req: ChatRequest):
    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            "Content-Type": "application/json",
        },
        json={
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": req.message}],
        },
        timeout=30,
    )
    reply = resp.json()["choices"][0]["message"]["content"]

    conversations.insert_one({
        "user_message": req.message,
        "assistant_reply": reply,
        "timestamp": datetime.utcnow()
    })

    return {"reply": reply}


@app.get("/healthz")
def health():
    return {"status": "ok"}


class Msg(BaseModel):
    role: str
    content: str


class ChatCompletionsReq(BaseModel):
    model: Optional[str] = "tm-chat-api"
    messages: List[Msg]


@app.get("/v1/models")
def models():
    return {
        "object": "list",
        "data": [{"id": "tm-chat-api", "object": "model"}]
    }


@app.post("/v1/chat/completions")
def chat_completions(req: ChatCompletionsReq):
    user_msg = next(
        (m.content for m in reversed(req.messages) if m.role == "user"),
        ""
    )

    resp = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
            "Content-Type": "application/json",
        },
        json={
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": user_msg}],
        },
        timeout=30,
    )
    reply = resp.json()["choices"][0]["message"]["content"]

    conversations.insert_one({
        "user_message": user_msg,
        "assistant_reply": reply,
        "timestamp": datetime.utcnow()
    })

    return {
        "id": "tm-chat-api-1",
        "object": "chat.completion",
        "model": req.model or "tm-chat-api",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": reply
                },
                "finish_reason": "stop"
            }
        ]
    }
