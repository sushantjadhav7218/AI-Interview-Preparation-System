from google import genai
from config import GEMINI_API_KEY,MODEL_NAME

#create gemini cilent

client=genai.Client(api_key=GEMINI_API_KEY)

# test prompt

prompt="Explain encapsulation in java in simple words."

#generate response

response=client.models.generate_content(model=MODEL_NAME , contents=prompt)

# print AI response

print(response.text)