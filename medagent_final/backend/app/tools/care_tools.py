def recommend_interim_care(orientation_level: str, red_flags: list) -> str:
    base = (
        "Recommandation intermédiaire (informatif uniquement) :\n"
        "• Repos et hydratation suffisante (1,5 à 2 litres d'eau par jour).\n"
        "• Surveiller l'évolution des symptômes.\n"
        "• Consulter rapidement un médecin en cas d'aggravation.\n"
    )
    if orientation_level == "eleve" or red_flags:
        return (
            "⚠️ ORIENTATION CLINIQUE ÉLEVÉE — Consultation médicale urgente recommandée.\n\n"
            + base
            + "• En cas de symptômes graves, appeler le 15 (SAMU) immédiatement.\n\n"
            "Ce système ne remplace pas une consultation médicale."
        )
    elif orientation_level == "modere":
        return (
            "⚡ ORIENTATION CLINIQUE MODÉRÉE — Consultation recommandée dans les 24-48h.\n\n"
            + base + "\nCe système ne remplace pas une consultation médicale."
        )
    else:
        return (
            "✅ ORIENTATION CLINIQUE FAIBLE — Surveillance à domicile recommandée.\n\n"
            + base + "\nCe système ne remplace pas une consultation médicale."
        )
