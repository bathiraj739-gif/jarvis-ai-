import os
from groq import Groq
import json
import logging

class Brain:
    def __init__(self, api_key=None, use_local_llm=False):
        """
        Initializes core intelligence using Groq (Fast API) or Ollama (Local).
        Set use_local_llm=True to use Ollama running locally.
        """
        self.use_local_llm = use_local_llm
        if not use_local_llm:
            self.client = Groq(api_key=api_key)
            self.model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        else:
            # If using Ollama, no API key is necessary. Requires requests.
            import requests 
            self.model = "llama3" # or "mistral"
            self.ollama_url = "http://localhost:11434/api/generate"
            
    def parse_intent(self, user_text):
        """
        Converts casual user speech into a precise multi-step execution block (JSON array).
        Example: "open YouTube and play a song" -> [{open_website}, {search_youtube}]
        """
        prompt = f"""
        You are JARVIS, an autonomous AI assistant operating a PC.
        The user has commanded: "{user_text}".

        You must break this command into a sequential array of executable steps.
        DO NOT respond with anything other than valid JSON. 
        
        Valid Actions:
        - "play_youtube" (args: "query") : Automatically opens youtube and starts playing the given query
        - "open_website" (args: "url") : Opens a valid URL in the default browser 
        - "open_app" (args: "app_name") : Launches a standard Windows application (like notepad, chrome, cmd)
        - "get_time" (args: null) : Reports the current real-world time
        - "speak" (args: "text") : Assistant talks strictly to the user to answer questions or respond conversationally

        For example, "open YouTube and play blinding lights" ->
        [
            {{"action": "play_youtube", "args": {{"query": "blinding lights"}}}},
            {{"action": "speak", "args": {{"text": "Playing blinding lights on YouTube."}}}}
        ]
        
        If the user is testing the assistant with "hello", simply return a "speak" action greeting them.
        
        MANDATORY RESPONSE FORMAT: Return ONLY the JSON Array. No markdown wraps (```json) inside response.
        """
        
        text_reply = ""
        
        # 1. GENERATE USING GROQ (API)
        if not self.use_local_llm:
            res = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            text_reply = res.choices[0].message.content.strip()
            
        # 2. GENERATE USING OLLAMA (LOCAL)
        else:
            import requests
            data = {"model": self.model, "prompt": prompt, "stream": False}
            res = requests.post(self.ollama_url, json=data)
            text_reply = res.json().get("response", "").strip()
            
        # 3. CLEANUP AND VALIDATE JSON
        if text_reply.startswith("```json"): text_reply = text_reply[7:]
        if text_reply.endswith("```"): text_reply = text_reply[:-3]

        try:
            steps = json.loads(text_reply.strip())
            return steps
        except Exception as e:
            return [{"action": "speak", "args": {"text": "I failed to process that multi-step command correctly."}}]
