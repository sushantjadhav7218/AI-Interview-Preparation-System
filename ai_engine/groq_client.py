from groq import Groq

from ai_engine.config import (
    GROQ_API_KEY,
    MODEL_NAME
)


class GroqClient:

    def __init__(self):

        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is missing."
            )

        self.client = Groq(
            api_key=GROQ_API_KEY
        )

    def generate_response(self, prompt):

        response = self.client.chat.completions.create(

            model=MODEL_NAME,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert technical interviewer. "
                        "Always return valid JSON only."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0.2,

            max_tokens=1200,

            response_format={
                "type": "json_object"
            }
        )

        return response.choices[0].message.content