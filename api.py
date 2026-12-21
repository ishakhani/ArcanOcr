
from fastapi import FastAPI, UploadFile, File, HTTPException
import os
import uuid
from test_ocr import process_document
from starlette.concurrency import run_in_threadpool


app = FastAPI(
    title="API OCR Courriers",
    description="API de traitement automatique des courriers",
    version="1.0.0"
)

@app.get("/")
def accueil():
    return {
        "message": "API OCR opérationnelle",
        "status": "success"
    }

@app.get("/health")
def health():
    return {
        "status": "OK"
    }


@app.post("/recevoir-document")
async def recevoir_document(file: UploadFile = File(...)):

    # Vérifier le type de fichier
    extensions_autorisees = [".pdf", ".png", ".jpg", ".jpeg",
                             ".bmp", ".tiff", ".tif", ".webp"]

    extension = os.path.splitext(file.filename)[1].lower()

    if extension not in extensions_autorisees:
        raise HTTPException(
            status_code=400,
            detail="Format de fichier non autorisé"
        )

    # Créer le dossier temporaire
    os.makedirs("uploads", exist_ok=True)

    # Créer un nom unique pour éviter les conflits
    nom_fichier = f"{uuid.uuid4().hex}{extension}"
    chemin_fichier = os.path.join("uploads", nom_fichier)

    # Enregistrer le document
    contenu = await file.read()

    if not contenu:
        raise HTTPException(
            status_code=400,
            detail="Le fichier est vide"
        )

    with open(chemin_fichier, "wb") as f:
        f.write(contenu)

    return {
        "message": "Document reçu avec succès",
        "nom_original": file.filename,
        "fichier_enregistre": nom_fichier,
        "taille_octets": len(contenu),
        "statut": "success"
    }


@app.post("/traiter-courrier")
async def traiter_courrier(file: UploadFile = File(...)):

    # Vérifier le format
    extensions_autorisees = [
        ".pdf", ".png", ".jpg", ".jpeg",
        ".bmp", ".tiff", ".tif", ".webp"
    ]

    extension = os.path.splitext(file.filename)[1].lower()

    if extension not in extensions_autorisees:
        raise HTTPException(
            status_code=400,
            detail="Format de fichier non autorisé"
        )

    # Créer le dossier de stockage
    os.makedirs("uploads", exist_ok=True)

    # Nom unique
    nom_fichier = f"{uuid.uuid4().hex}{extension}"
    chemin_fichier = os.path.join("uploads", nom_fichier)

    # Enregistrer le document
    contenu = await file.read()

    if not contenu:
        raise HTTPException(
            status_code=400,
            detail="Le fichier est vide"
        )

    with open(chemin_fichier, "wb") as f:
        f.write(contenu)

    try:
        # Lancer le programme OCR existant
        resultat = await run_in_threadpool(
            process_document,
            chemin_fichier
        )

        return {
            "message": "Document traité avec succès",
            "nom_document": file.filename,
            "resultat": resultat
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur pendant le traitement OCR : {str(e)}"
        )
