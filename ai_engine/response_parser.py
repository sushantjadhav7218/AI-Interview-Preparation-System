import json


def parse_ai_response(ai_response):

    try:

        # Remove unwanted spaces
        ai_response = ai_response.strip()

        # Remove markdown JSON block if Groq returns it
        if ai_response.startswith("```json"):
            ai_response = ai_response[7:]

        if ai_response.startswith("```"):
            ai_response = ai_response[3:]

        if ai_response.endswith("```"):
            ai_response = ai_response[:-3]

        ai_response = ai_response.strip()

        # Convert JSON string to Python dictionary
        result = json.loads(ai_response)

        # Default structure
        final_result = {
            "score": 0,
            "correct": False,
            "technical_knowledge": 0,
            "strengths": [],
            "weaknesses": [],
            "missing_topics": [],
            "improved_answer": "",
            "feedback": ""
        }

        # Copy AI values safely
        final_result["score"] = result.get("score", 0)
        final_result["correct"] = result.get("correct", False)
        final_result["technical_knowledge"] = result.get(
            "technical_knowledge", 0
        )

        final_result["strengths"] = result.get(
            "strengths", []
        )

        final_result["weaknesses"] = result.get(
            "weaknesses", []
        )

        final_result["missing_topics"] = result.get(
            "missing_topics", []
        )

        final_result["improved_answer"] = result.get(
            "improved_answer", ""
        )

        final_result["feedback"] = result.get(
            "feedback", ""
        )

        return final_result

    except json.JSONDecodeError as e:

        print("JSON Parsing Error:", e)
        print("AI Response:", ai_response)

        return {
            "score": 0,
            "correct": False,
            "technical_knowledge": 0,
            "strengths": [],
            "weaknesses": [],
            "missing_topics": [],
            "improved_answer": "",
            "feedback": "Unable to analyze the answer."
        }

    except Exception as e:

        print("Parser Error:", e)

        return {
            "score": 0,
            "correct": False,
            "technical_knowledge": 0,
            "strengths": [],
            "weaknesses": [],
            "missing_topics": [],
            "improved_answer": "",
            "feedback": "An error occurred during AI evaluation."
        }