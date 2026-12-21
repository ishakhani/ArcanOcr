
import json
import re
import unicodedata
from pathlib import Path
from datetime import datetime


# =====================================================
# CONFIGURATION
# =====================================================

RESULT_DIR = Path("resultats")

REFERENCE_PATTERN = re.compile(
    r"\b[A-Z0-9]+(?:[/\-][A-Z0-9]+){2,}\b",
    re.IGNORECASE
)

MONTHS = {
    "janvier": "01",
    "fevrier": "02",
    "mars": "03",
    "avril": "04",
    "mai": "05",
    "juin": "06",
    "juillet": "07",
    "aout": "08",
    "septembre": "09",
    "octobre": "10",
    "novembre": "11",
    "decembre": "12"
}


# =====================================================
# NORMALISATION
# =====================================================

def remove_accents(text):
    text = unicodedata.normalize("NFD", text)
    return "".join(
        char for char in text
        if unicodedata.category(char) != "Mn"
    )


def normalize_text(text):
    text = remove_accents(str(text))
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_date(value):
    if not value:
        return None

    value = normalize_text(value)

    # Format : 14/12/2026 ou 14-12-2026
    match = re.search(
        r"\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b",
        value
    )

    if match:
        day, month, year = match.groups()

        try:
            return datetime(
                int(year), int(month), int(day)
            ).strftime("%Y-%m-%d")
        except ValueError:
            return None

    # Format : 14 décembre 2026
    match = re.search(
        r"\b(\d{1,2})\s+"
        r"(janvier|fevrier|mars|avril|mai|juin|"
        r"juillet|aout|septembre|octobre|novembre|decembre)"
        r"\s+(\d{4})\b",
        value
    )

    if match:
        day, month_name, year = match.groups()
        month = MONTHS[month_name]

        try:
            return datetime(
                int(year), int(month), int(day)
            ).strftime("%Y-%m-%d")
        except ValueError:
            return None

    return None


# =====================================================
# PREPARATION DU TEXTE
# =====================================================

def get_lines(all_pages):
    lines = []

    for page in all_pages:
        text = page.get("texte", "")

        for line in text.splitlines():
            line = re.sub(r"\s+", " ", line).strip()

            if line:
                lines.append(line)

    return lines


# =====================================================
# EXTRACTION DES CHAMPS EXPLICITES
# =====================================================

def extract_labeled_field(labels, lines):
    for index, line in enumerate(lines):

        normalized = normalize_text(line)

        for label in labels:

            normalized_label = normalize_text(label)

            pattern = (
                r"^\s*" + re.escape(normalized_label) +
                r"\s*[:.\-]?\s*(.*)$"
            )

            match = re.match(pattern, normalized)

            if match:
                value = match.group(1).strip()

                # Si la valeur est sur la ligne suivante
                if not value and index + 1 < len(lines):
                    value = lines[index + 1].strip()

                if value:
                    return value

    return None


# =====================================================
# EXTRACTION DE LA REFERENCE
# =====================================================

def extract_reference(lines):

    for index, line in enumerate(lines):

        normalized = normalize_text(line)

        if re.search(r"\b(ref|reference)\b", normalized):

            match = REFERENCE_PATTERN.search(line)

            if match:
                return match.group(0)

            if index + 1 < len(lines):
                match = REFERENCE_PATTERN.search(lines[index + 1])

                if match:
                    return match.group(0)

    # Recherche générale si aucun libellé n'existe
    for line in lines:
        match = REFERENCE_PATTERN.search(line)

        if match:
            return match.group(0)

    return None


# =====================================================
# EXTRACTION DE LA DATE
# =====================================================

def extract_date(lines):

    date_pattern = re.compile(
        r"\b\d{1,2}\s+"
        r"(?:janvier|fevrier|mars|avril|mai|juin|"
        r"juillet|aout|septembre|octobre|novembre|decembre)"
        r"\s+\d{4}\b",
        re.IGNORECASE
    )

    numeric_pattern = re.compile(
        r"\b\d{1,2}[/\-]\d{1,2}[/\-]\d{4}\b"
    )

    # Priorité aux lignes contenant une indication de date
    for line in lines:

        normalized = normalize_text(line)

        if re.search(r"\b(date|le)\b", normalized):

            match = date_pattern.search(normalized)

            if not match:
                match = numeric_pattern.search(normalized)

            if match:
                return normalize_date(match.group(0))

    # Recherche générale dans le document
    for line in lines:

        match = date_pattern.search(normalize_text(line))

        if not match:
            match = numeric_pattern.search(line)

        if match:
            return normalize_date(match.group(0))

    return None


# =====================================================
# EXTRACTION DU DESTINATAIRE
# =====================================================

def extract_recipient(lines):

    # Recherche explicite
    recipient = extract_labeled_field(
        ["destinataire", "a l'attention de"],
        lines
    )

    if recipient:
        return recipient

    # Recherche contextuelle
    for index, line in enumerate(lines):

        normalized = normalize_text(line)

        if re.match(
            r"^(a monsieur|a madame|a messieurs|"
            r"monsieur|madame|a l'attention de)\b",
            normalized
        ):

            result = [line.strip()]

            # Récupérer les lignes suivantes utiles
            for next_line in lines[index + 1:index + 3]:

                if re.match(
                    r"^(objet|ref|reference|date)\b",
                    normalize_text(next_line)
                ):
                    break

                result.append(next_line.strip())

            return " - ".join(result)

    return None


# =====================================================
# EXTRACTION DE L'EXPEDITEUR
# =====================================================

def extract_sender(lines):

    # Recherche explicite
    sender = extract_labeled_field(
        ["expediteur", "emetteur", "societe emettrice"],
        lines
    )

    if sender:
        return sender

    # Recherche dans l'en-tête du document
    # On examine uniquement les premières lignes.
    for line in lines[:8]:

        normalized = normalize_text(line)

        if (
            len(line) >= 3
            and len(line) <= 100
            and not re.search(
                r"\b(ref|reference|date|objet|facture)\b",
                normalized
            )
            and line.isupper()
            and re.search(r"[A-Z]", line)
        ):
            return line.strip()

    return None


# =====================================================
# CALCUL DU SCORE OCR
# =====================================================

def calculate_ocr_score(scores):

    if not scores:
        return None

    valid_scores = []

    for score in scores:
        try:
            value = float(score)

            if 0 <= value <= 1:
                valid_scores.append(value)

        except (TypeError, ValueError):
            continue

    if not valid_scores:
        return None

    return round(
        sum(valid_scores) / len(valid_scores), 4
    )


# =====================================================
# GENERATION DU RESULTAT
# =====================================================

def generate_courrier(all_pages, ocr_scores=None):

    lines = get_lines(all_pages)

    result = {
        "type_document": "courrier",
        "expediteur": extract_sender(lines),
        "destinataire": extract_recipient(lines),
        "reference": extract_reference(lines),
        "date_document": extract_date(lines),
        "objet": extract_labeled_field(
            ["objet", "sujet"], lines
        ),
        "score_ocr_moyen": calculate_ocr_score(ocr_scores),
        "statut_extraction": None,
        "erreurs": [],
        "avertissements": []
    }

    # Vérification des champs obligatoires
    required_fields = [
        "expediteur",
        "destinataire",
        "reference",
        "date_document",
        "objet"
    ]

    for field in required_fields:

        if not result[field]:
            result["erreurs"].append(
                f"Champ obligatoire absent ou invalide : {field}"
            )

    # Vérification de la référence
    if result["reference"]:
        if not REFERENCE_PATTERN.fullmatch(
            result["reference"]
        ):
            result["avertissements"].append(
                "Format de référence inhabituel."
            )

    # Vérification de l'objet
    if result["objet"] and len(result["objet"]) < 3:
        result["avertissements"].append(
            "Objet trop court pour être fiable."
        )

    # Statut final
    if result["erreurs"] or result["avertissements"]:
        result["statut_extraction"] = "a_verifier"
    else:
        result["statut_extraction"] = "success"

    # Enregistrement JSON
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = RESULT_DIR / "courrier.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("\nRésultat de l'extraction :")
    print(json.dumps(result, ensure_ascii=False, indent=4))
    print(f"\nJSON enregistré : {output_path}")

    return result
