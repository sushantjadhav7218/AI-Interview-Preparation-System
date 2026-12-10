import json


def build_interview_prompt(
    role,
    difficulty,
    question,
    expected_answer,
    keywords,
    student_answer
):

    response_format = {
        "score": 0,
        "correct": False,
        "technical_knowledge": 0,
        "strengths": [],
        "weaknesses": [],
        "missing_topics": [],
        "improved_answer": "",
        "feedback": ""
    }

    prompt = f"""
You are an expert technical interviewer.

Evaluate the candidate's answer.

Role:
{role}

Difficulty:
{difficulty}

Question:
{question}

Expected Answer:
{expected_answer}

Important Keywords:
{keywords}

Candidate Answer:
{student_answer}

Evaluate the answer based on technical correctness,
expected answer, keywords and answer quality.

Return ONLY valid JSON.

The JSON format must be:

{json.dumps(response_format, indent=4)}

Rules:

- score must be between 0 and 100
- correct must be true or false
- technical_knowledge must be between 0 and 100
- strengths must be a list
- weaknesses must be a list
- missing_topics must be a list
- Do not return markdown
- Do not return anything outside JSON
"""

    return prompt