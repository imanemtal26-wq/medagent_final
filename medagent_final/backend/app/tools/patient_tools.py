PATIENT_QUESTIONS = [
    "Depuis combien de temps ressentez-vous ces symptômes ?",
    "Comment évaluez-vous l'intensité de vos symptômes sur une échelle de 1 à 10 ?",
    "Avez-vous de la fièvre ? Si oui, quelle est votre température ?",
    "Avez-vous des antécédents médicaux importants ou prenez-vous des médicaments actuellement ?",
    "Avez-vous d'autres symptômes associés comme des nausées, maux de tête ou difficultés respiratoires ?",
]


def get_next_question(question_count: int) -> str:
    if question_count < len(PATIENT_QUESTIONS):
        return PATIENT_QUESTIONS[question_count]
    return None
