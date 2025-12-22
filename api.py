from groq import Groq
import os
from dotenv import load_dotenv
import json
from schemas import AGENT_PROMPT, Cliente, schema_json

load_dotenv()

API_KEY = os.getenv("API_KEY")





class GroqResponse():
    def __init__(self, API_KEY) -> None:
        self.client = Groq(api_key=API_KEY)
    
    def structured_output_response(self, config, OutputSchema, AGENT_PROMPT,user_prompt):
        return self.client.chat.completions.create(
            model=config["model"],
            temperature=config["temperature"],
            max_completion_tokens=config["max_tokens"],
            reasoning_effort=config["reasoning_effort"],
            messages=[
                {"role": "system", "content": f"{AGENT_PROMPT}\n\nRespond with a JSON object following this schema:\n{json.dumps(OutputSchema.model_json_schema(), indent=2)}"},
                {"role": "user", "content":  f"{user_prompt}"},
            ],
            response_format={"type": "json_object"}
        )
