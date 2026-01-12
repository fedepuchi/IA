from groq import Groq
import os
from dotenv import load_dotenv
import json


load_dotenv()

API_KEY = os.getenv("API_KEY")





class GroqResponse():
    def __init__(self, API_KEY) -> None:
        self.client = Groq(api_key=API_KEY)
    
    def structured_output_response(self, config, OutputSchema, AGENT_PROMPT, user_prompt):
        return self.client.chat.completions.create(
            model=config["model"],
            temperature=0,  # importante
            max_completion_tokens=config["max_tokens"],
            reasoning_effort=config["reasoning_effort"],
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"{AGENT_PROMPT}\n\n"
                        "Respond ONLY with a valid JSON object.\n"
                        "Do not include explanations, markdown, or text outside JSON.\n"
                        f"The JSON must follow this schema:\n"
                        f"{json.dumps(OutputSchema.model_json_schema(), indent=2)}"
                    )
                },
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": "{"},
            ],
        )

    def structured_validated_response(self, config, OutputSchema, query_data, AGENT_PROMPT):
        """
        structured output response with inner validation
        Usually for inner llm calls e.g., call inside an agent tool
        Returns validated schema object
        """
        response = self.structured_output_response(config, OutputSchema, query_data, AGENT_PROMPT)
        validated = OutputSchema.model_validate(json.loads(response.choices[0].message.content))
        return validated