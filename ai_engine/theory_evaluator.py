from ai_engine.prompt_builder import build_interview_prompt
from ai_engine.groq_client import GroqClient
from ai_engine.response_parser import parse_ai_response


class TheoryEvaluator:

    def __init__(self):
        self.groq = GroqClient()

    def evaluate(
        self,
        role,
        difficulty,
        question,
        expected_answer,
        keywords,
        student_answer
    ):

        prompt = build_interview_prompt(
            role=role,
            difficulty=difficulty,
            question=question,
            expected_answer=expected_answer,
            keywords=keywords,
            student_answer=student_answer
        )

        ai_response = self.groq.generate_response(prompt)

        print("\nAI RESPONSE:")
        print(ai_response)

        result = parse_ai_response(ai_response)

        return result