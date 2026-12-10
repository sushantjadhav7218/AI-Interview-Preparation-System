from ai_engine.theory_evaluator import TheoryEvaluator


class AnswerEvaluator:

    def __init__(self):
        self.theory_evaluator = TheoryEvaluator()

    def evaluate_answer(
        self,
        role,
        difficulty,
        question,
        expected_answer,
        keywords,
        student_answer
    ):

        result = self.theory_evaluator.evaluate(
            role=role,
            difficulty=difficulty,
            question=question,
            expected_answer=expected_answer,
            keywords=keywords,
            student_answer=student_answer
        )

        return result