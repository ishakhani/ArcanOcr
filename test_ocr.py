
import os
import json
from PIL import report
import pymupdf

from document_classifier import classify_document
from paddleocr import PaddleOCR
from pdf_reader import analyze_pdf
from preprocessing import preprocess_image
from extraction import generate_courrier
# ==========================================
# 1. CONFIGURATION
# ==========================================

ocr = PaddleOCR(
    lang="fr",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False
)

IMAGE_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tiff",
    ".tif",
    ".webp"
)

PDF_EXTENSION = ".pdf"


# ==========================================
# 2. PREPARATION DES DOSSIERS
# ==========================================

os.makedirs("output", exist_ok=True)
os.makedirs("resultats", exist_ok=True)


# ==========================================
# 3. ENREGISTREMENT DU TEXTE
# ==========================================

def save_text(all_pages, filename):

    output_path = os.path.join("resultats", filename)

    with open(output_path, "w", encoding="utf-8") as file:

        for page in all_pages:

            file.write(
                f"\n--- PAGE {page['page']} ---\n"
            )

            file.write(
                f"Methode : {page['methode']}\n"
            )

            file.write(page["texte"] + "\n")

    print("\nTexte enregistre dans :", output_path)


# ==========================================
# 4. TRAITEMENT DES IMAGES
# ==========================================

def process_image(image_path):

    print("\n===== TRAITEMENT DE L'IMAGE =====")

    try:
        # Prétraitement
        processed_path = "output/image_amelioree.png"

        preprocess_image(image_path, processed_path)

        # OCR
        result = ocr.predict(input=processed_path)

        all_pages = []
        all_scores = []

        for page in result:

            page.print()

            texts = page.get("rec_texts", [])
            scores = page.get("rec_scores", [])
            all_scores.extend(scores)
            extracted_text = "\n".join(texts)

            all_pages.append({
                "page": 1,
                "methode": "PaddleOCR + Preprocessing",
                "texte": "\n".join(texts)
            })

            page.save_to_json("output")
            page.save_to_img("output")

        # Enregistrement
        save_text(all_pages, "texte_extrait.txt")
        classification = classify_document(all_pages)
        print("\n===== CLASSIFICATION DU DOCUMENT =====")
        print(json.dumps(classification,ensure_ascii=False, indent=4))
        return generate_courrier(all_pages, all_scores)

        print("\nOCR terminé avec succès.")

    except Exception as error:

        print("Erreur pendant le traitement :", error)

# ==========================================
# 5. TRAITEMENT DES PDF
# ==========================================

def process_pdf(pdf_path):

    print("\n===== DEBUT DU TRAITEMENT PDF =====")

    # Analyse du PDF
    report = analyze_pdf(pdf_path)

    os.makedirs("resultats", exist_ok=True)

    with open(
        "resultats/rapport_pdf.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4
        )
    print("Nombre de pages :", report["nombre_pages"])

    document = pymupdf.open(pdf_path)

    all_pages = []
    all_scores = []

    for page_number, page_info in enumerate(report["pages"]):

        page = document[page_number]

        print(
            f"\nTraitement de la page {page_number + 1}"
        )

        if page_info["type"] == "pdf_texte":

            print("Extraction directe du texte.")

            text = page.get_text("text")

            method = "PyMuPDF"

        else:

            print("Lancement de PaddleOCR...")

            pix = page.get_pixmap(
                dpi=300,
                alpha=False
            )

            image_path = os.path.join(
                "output",
                f"page_{page_number + 1}.png"
            )

            pix.save(image_path)

             # Prétraitement de la page convertie en image
            processed_path = f"output/page_{page_number + 1}_amelioree.png"

            preprocess_image(image_path, processed_path)

                # OCR sur la page améliorée
            result = ocr.predict(input=processed_path)

            page_text = []

            for res in result:

                res.print()

                texts = res.get("rec_texts", [])
                scores = res.get("rec_scores", [])
                all_scores.extend(scores)
                page_text.extend(texts)

                res.save_to_json("output")
                res.save_to_img("output")

            text = "\n".join(page_text)

            method = "PaddleOCR"

        all_pages.append({
            "page": page_number + 1,
            "methode": method,
            "texte": text
        })

    document.close()

    save_text(all_pages, "texte_extrait.txt")

    classification = classify_document(all_pages)

    print("\n===== CLASSIFICATION DU DOCUMENT =====")
    print(json.dumps(
    classification,
    ensure_ascii=False,
    indent=4
    ))
    return generate_courrier(all_pages, all_scores)
    print("\n===== TRAITEMENT PDF TERMINE =====")


# ==========================================
# 6. DETECTION AUTOMATIQUE DU FORMAT
# ==========================================

def process_document(file_path):

    if not os.path.exists(file_path):
        print("Erreur : fichier introuvable.")
        return

    extension = os.path.splitext(file_path)[1].lower()

    if extension == PDF_EXTENSION:

        process_pdf(file_path)

    elif extension in IMAGE_EXTENSIONS:

        process_image(file_path)

    else:

        print("Format non supporte :", extension)


# ==========================================
# 7. EXECUTION
# ==========================================

if __name__ == "__main__":

    print("===== SYSTEME OCR =====")

    file_path = input(
        "Entrez le chemin du fichier PDF ou image : "
    ).strip().strip('"')

    process_document(file_path)
