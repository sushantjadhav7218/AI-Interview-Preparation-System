from ai_engine.groq_client import GroqClient


groq = GroqClient()

response = groq.generate_response(
    """
    Return this information as JSON:

    {
        "status": "success",
        "message": "Groq AI is working"
    }
    """
)

print(response)