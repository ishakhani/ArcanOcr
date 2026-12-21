
import os
import json
import pymupdf
import string


def analyze_text_quality(text):

    # Nettoyage du texte
    text = " ".join(text.split())

    total_chars = len(text)

    if total_chars == 0:
        return {
            "qualite": "faible",
            "score": 0,
            "raisons": ["Aucun texte extractible"]
        }

    # Caractères imprimables
    printable_chars = sum(
        char.isprintable() for char in text
    )

    printable_ratio = printable_chars / total_chars

    # Lettres et chiffres
    alphanumeric_chars = sum(
        char.isalnum() for char in text
    )

    alphanumeric_ratio = alphanumeric_chars / total_chars

    # Caractères inhabituels
    unusual_chars = sum(
        not char.isalnum()
        and not char.isspace()
        and char not in string.punctuation
        and char not in "àâäéèêëîïôöùûüÿçœæÀÂÄÉÈÊËÎÏÔÖÙÛÜŸÇŒÆ"
        for char in text
    )

    unusual_ratio = unusual_chars / total_chars

    # Vérification de la qualité
    reasons = []

    if total_chars < 30:
        reasons.append("Texte trop court")

    if alphanumeric_chars < 20:
        reasons.append("Pas assez de lettres ou de chiffres")

    if printable_ratio < 0.90:
        reasons.append("Trop de caractères non imprimables")

    if unusual_ratio > 0.15:
        reasons.append("Trop de caractères inhabituels")

    # Score indicatif de qualité
    score = 100

    if total_chars < 30:
        score -= 40

    if alphanumeric_chars < 20:
        score -= 20

    if printable_ratio < 0.90:
        score -= 20

    if unusual_ratio > 0.15:
        score -= 30

    score = max(0, score)

    quality = "bonne" if not reasons else "faible"

    return {
        "qualite": quality,
        "score": score,
        "raisons": reasons,
        "nombre_caracteres": total_chars,
        "caracteres_alphanumeriques": alphanumeric_chars,
        "ratio_imprimable": round(printable_ratio, 3),
        "ratio_inhabituel": round(unusual_ratio, 3)
    }


def analyze_pdf(pdf_path):

    if not os.path.exists(pdf_path):
        raise FileNotFoundError(
            f"Fichier introuvable : {pdf_path}"
        )

    if not pdf_path.lower().endswith(".pdf"):
        raise ValueError("Le fichier doit être un PDF.")

    document = pymupdf.open(pdf_path)

    if document.is_encrypted:
        document.close()
        raise ValueError(
            "Le PDF est protégé par un mot de passe."
        )

    if len(document) == 0:
        document.close()
        raise ValueError(
            "Le PDF ne contient aucune page."
        )

    report = {
        "fichier": os.path.basename(pdf_path),
        "nombre_pages": len(document),
        "pages_texte": 0,
        "pages_ocr": 0,
        "pages": []
    }

    for page_number, page in enumerate(document, start=1):

        # Extraction du texte
        text = page.get_text("text").strip()

        # Analyse de la qualité du texte
        quality = analyze_text_quality(text)

        # Détection des images présentes sur la page
        images = page.get_images(full=True)
        has_images = len(images) > 0

        # Décision de traitement
        if quality["qualite"] == "bonne":

            page_type = "pdf_texte"
            report["pages_texte"] += 1

        else:

            page_type = "scan_ou_sans_texte"
            report["pages_ocr"] += 1

        page_info = {
            "numero": page_number,
            "type": page_type,
            "qualite_texte": quality["qualite"],
            "score_qualite": quality["score"],
            "raisons_ocr": quality["raisons"],
            "contient_images": has_images,
            "nombre_images": len(images),
            "texte_extrait": text
        }

        report["pages"].append(page_info)

    document.close()

    return report


# ==========================================
# TEST DU MODULE
# ==========================================

if __name__ == "__main__":

    pdf_path = "test_courrier_ocr.pdf"

    try:

        result = analyze_pdf(pdf_path)

        os.makedirs("resultats", exist_ok=True)

        with open(
            "resultats/rapport_pdf.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                result,
                file,
                ensure_ascii=False,
                indent=4
            )

        print("\n===== RAPPORT D'ANALYSE PDF =====")

        print("Fichier :", result["fichier"])

        print("Nombre de pages :", result["nombre_pages"])

        print("Pages avec texte :", result["pages_texte"])

        print("Pages nécessitant OCR :", result["pages_ocr"])

        for page in result["pages"]:

            print("\nPage :", page["numero"])

            print("Type :", page["type"])

            print("Qualité :", page["qualite_texte"])

            print("Score :", page["score_qualite"], "/100")

            print("Contient des images :", page["contient_images"])

            if page["raisons_ocr"]:

                print("Raisons :")

                for reason in page["raisons_ocr"]:
                    print("-", reason)

        print("\nRapport enregistré avec succès.")

    except Exception as error:

        print("\nErreur :", error)
