"""
This script interacts with the OLLAMA (Online Learning Language Model) API to obtain AI-generated content based on a given prompt.
"""

import ollama, os, asyncio
from typing import Dict, List, Set
from dotenv import load_dotenv
from openai import OpenAI
from backend.utils.sanitize import clean_and_parse_json

# Load environment variables from a .env file
load_dotenv()

# # Load the language model for the API if available, otherwise use the default model
# LLM_MODEL = os.getenv("LLM_MODEL", "gemma3:12b")
# OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
# OLLAMA_API_URL = f"{OLLAMA_URL}/api/chat"

# # Connect to the OLLAMA API client with the specified host URL
# ollama_client = ollama.Client(host=OLLAMA_URL)

# async def call_ollama(system_prompt: str, user_prompt: str, assistant_prompt: str) -> str:
#     """
#     Non-blocking wrapper around Ollama Python client.
#     """
#     def sync_call():
#         messages = [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": user_prompt},
#         ]
#         if assistant_prompt:
#             messages.append({"role": "assistant", "content": assistant_prompt})
#         response = ollama_client.chat(model=LLM_MODEL, messages=messages, options={"temperature": 0.5, "top_p": 0.9})
#         return response['message']['content']

#     return await asyncio.to_thread(sync_call)
    

# async def call_ollama2(system_prompt: str, user_prompt: str, assistant_prompt: str) -> Dict[str, str]:
#     """
#     Non-blocking wrapper around Ollama Python client to generate AI content
#     and sanitize the response.
#     """
#     def sync_call():
#         messages = [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": user_prompt},
#         ]
#         if assistant_prompt:
#             messages.append({"role": "assistant", "content": assistant_prompt})
#         # Call the original Ollama client synchronously
#         response = ollama_client.chat(
#             model=LLM_MODEL,
#             messages=messages,
#             options={"temperature": 0.5, "top_p": 0.9}
#         )
#         raw_content = response['message']['content']
#         return clean_and_parse_json(raw_content)

#     try:
#         return await asyncio.to_thread(sync_call)
#     except Exception as e:
#         print(f"[ERROR] Ollama call failed: {e}")
#         return {"error": str(e)}
    
    
    
LLM_MODEL = os.getenv("VLLM_MODEL", "Qwen/Qwen2.5-7B-Instruct-AWQ")
VLLM_URL = os.getenv("VLLM_URL", "http://172.27.11.69:8000/v1")

# === CONNECT TO vLLM (OpenAI-compatible) ===
client = OpenAI(
    api_key="EMPTY",  # vLLM requires no key
    base_url=VLLM_URL
)

# === FUNCTION 1: BASIC TEXT COMPLETION ===
async def call_ollama(system_prompt: str, user_prompt: str, assistant_prompt: str) -> str:
    def sync_call():
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        if assistant_prompt:
            messages.append({"role": "assistant", "content": assistant_prompt})

        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.5,
            top_p=0.9,
        )
        return response.choices[0].message.content.strip()

    return await asyncio.to_thread(sync_call)

# === FUNCTION 2: STRUCTURED COMPLETION (JSON etc) ===
async def call_ollama2(system_prompt: str, user_prompt: str, assistant_prompt: str) -> Dict[str, str]:
    def sync_call():
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        if assistant_prompt:
            messages.append({"role": "assistant", "content": assistant_prompt}) 
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.5,
            top_p=0.9,
        )
        raw_content = response.choices[0].message.content.strip()
        return clean_and_parse_json(raw_content)

    try:
        return await asyncio.to_thread(sync_call)
    except Exception as e:
        print(f"[ERROR] vLLM call failed: {e}")
        return {"error": str(e)}