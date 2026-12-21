
from document_classifier import classify_document

documents = {

    "Facture": """
        FACTURE N F-2026-001
        Fournisseur : Atelier Benali
        Client : SARL Exemple
        Date : 09/12/2026
        Montant HT : 10000 DA
        TVA : 19 %
        Total TTC : 11900 DA
    """,

    "Courrier": """
        SONELGAZ
        Réf : SG/DF/2026/0148
        Alger, le 14 Décembre 2026
        À Monsieur le Directeur
        Objet : Demande de formation
        Nous vous prions de bien vouloir étudier
        notre demande.
        Veuillez agréer nos salutations distinguées.
    """,

    "Attestation": """
        ATTESTATION DE TRAVAIL
        Nous attestons que Monsieur Ahmed
        travaille au sein de notre établissement.
        La présente attestation est délivrée
        pour servir et valoir ce que de droit.
    """,

    "Rapport": """
        RAPPORT D'ACTIVITE
        Introduction
        Analyse des résultats obtenus.
        Recommandations
        Conclusion
    """,

    "Formulaire": """
        FORMULAIRE D'INSCRIPTION
        Nom et prénom :
        Date de naissance :
        Lieu de naissance :
        Signature :
    """
}

for name, text in documents.items():

    pages = [{"page": 1, "texte": text}]

    result = classify_document(pages)

    print("\nDocument :", name)
    print("Résultat :", result["type_document"])
    print("Statut :", result["statut_classification"])
    print("Scores :", result["scores"])
