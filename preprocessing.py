
import cv2
import numpy as np
import os


def correct_skew(image):

    # Convertir en niveaux de gris pour détecter l'inclinaison
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Binarisation pour isoler le texte
    _, binary = cv2.threshold(
        gray,
        0,
        255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )

    coordinates = np.column_stack(np.where(binary > 0))

    # Pas assez de pixels pour estimer l'angle
    if len(coordinates) < 100:
        return image

    angle = cv2.minAreaRect(coordinates)[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    # Ignorer les inclinaisons presque nulles
    if abs(angle) < 0.5 or abs(angle) > 15:
        return image

    height, width = image.shape[:2]

    center = (width // 2, height // 2)

    matrix = cv2.getRotationMatrix2D(
        center,
        angle,
        1.0
    )

    corrected = cv2.warpAffine(
        image,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE
    )

    return corrected


def preprocess_image(image_path, output_path):

    if not os.path.exists(image_path):
        raise FileNotFoundError(
            f"Image introuvable : {image_path}"
        )

    # Lecture de l'image
    image = cv2.imread(image_path)

    if image is None:
        raise ValueError(
            "Impossible de lire cette image."
        )

    # 1. Correction de l'inclinaison
    image = correct_skew(image)

    # 2. Conversion en niveaux de gris
    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    # 3. Amélioration du contraste
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)

    # 4. Réduction du bruit
    denoised = cv2.fastNlMeansDenoising(
        enhanced,
        None,
        h=10,
        templateWindowSize=7,
        searchWindowSize=21
    )

    # Enregistrer l'image améliorée
    os.makedirs(
        os.path.dirname(output_path) or ".",
        exist_ok=True
    )

    success = cv2.imwrite(
        output_path,
        denoised
    )

    if not success:
        raise IOError(
            "Impossible d'enregistrer l'image traitée."
        )

    print("Prétraitement terminé :", output_path)

    return output_path


if __name__ == "__main__":

    input_path = input(
        "Chemin de l'image à améliorer : "
    ).strip().strip('"')

    output_path = "output/image_amelioree.png"

    try:

        preprocess_image(
            input_path,
            output_path
        )

        print("Image prête pour PaddleOCR.")

    except Exception as error:

        print("Erreur :", error)
