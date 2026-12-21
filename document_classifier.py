
import re
import unicodedata


# =====================================================
# NORMALISATION
# =====================================================

def normalize_text(text):
    text = unicodedata.normalize("NFD", str(text))

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )

    text = text.lower()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# MOTS-CLES PAR TYPE DE DOCUMENT
# =====================================================

DOCUMENT_TYPES = {

    "facture": {
        "facture": 5,
        "invoice": 5,
        "montant ttc": 4,
        "montant ht": 4,
        "total ttc": 4,
        "total ht": 3,
        "tva": 2,
        "quantite": 2,
        "prix unitaire": 3,
        "numero facture": 4,
        "net a payer": 4
    },

    "courrier": {
        "objet": 2,
        "monsieur": 1,
        "madame": 1,
        "veuillez agreer": 3,
        "nous vous prions": 3,
        "cordialement": 2,
        "lettre": 2,
        "reference": 1,
        "ref": 1
    },

    "attestation": {
        "attestation": 5,
        "certifie que": 3,
        "il est atteste": 4,
        "nous attestons": 4,
        "certificat": 3,
        "est delivree": 2
    },

    "demande": {
        "demande": 3,
        "je sollicite": 4,
        "nous sollicitons": 4,
        "j'ai l'honneur": 3,
        "priere de": 2,
        "sollicite": 3
    },

    "rapport": {
        "rapport": 4,
        "introduction": 2,
        "conclusion": 2,
        "resultats": 2,
        "analyse": 2,
        "recommandations": 2
    },

    "formulaire": {
        "formulaire": 5,
        "nom et prenom": 3,
        "date de naissance": 3,
        "lieu de naissance": 3,
        "signature": 1,
        "a remplir": 3,
        "case a cocher": 3
    }
}


# =====================================================
# RECUPERATION DU TEXTE
# =====================================================

def get_document_text(all_pages):

    texts = []

    for page in all_pages:

        text = page.get("texte", "")

        if text:
            texts.append(text)

    return "\n".join(texts)


# =====================================================
# CLASSIFICATION
# =====================================================

def classify_document(all_pages):

    original_text = get_document_text(all_pages)
    text = normalize_text(original_text)

    scores = {}

    # Calcul du score pour chaque catégorie
    for document_type, keywords in DOCUMENT_TYPES.items():

        score = 0

        for keyword, weight in keywords.items():

            normalized_keyword = normalize_text(keyword)

            # Recherche du mot ou de l'expression
            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(normalized_keyword)
                + r"(?![a-z0-9])"
            )

            occurrences = len(
                re.findall(pattern, text)
            )

            score += min(occurrences, 3) * weight

        scores[document_type] = score

    # Classement des catégories
    sorted_scores = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best_type, best_score = sorted_scores[0]
    second_score = sorted_scores[1][1]

    # Aucun indice suffisant
    if best_score < 3:

        return {
            "type_document": "inconnu",
            "score_classification": 0,
            "statut_classification": "a_verifier",
            "scores": scores
        }

    # Cas où plusieurs catégories sont trop proches
    if second_score > 0 and best_score < second_score * 1.2:

        return {
            "type_document": "inconnu",
            "score_classification": 0,
            "statut_classification": "ambigu",
            "scores": scores
        }

    # Score indicatif, pas une probabilité statistique
    confidence = round(
        best_score / (best_score + second_score + 1),
        2
    )

    return {
        "type_document": best_type,
        "score_classification": confidence,
        "statut_classification": "identifie",
        "scores": scores
    }
