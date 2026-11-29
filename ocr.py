import easyocr
import cv2

# Initialiser OCR
reader = easyocr.Reader(['en', 'ar'], gpu=False)


def lire_plaque(image):
    """
    Lire le texte dans l'image du véhicule.
    """

    if image is None or image.size == 0:
        return None

    # Convertir en niveaux de gris
    gris = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    # Améliorer la qualité
    gris = cv2.resize(
        gris,
        None,
        fx=2,
        fy=2,
        interpolation=cv2.INTER_CUBIC
    )

    # Reconnaissance du texte
    resultat = reader.readtext(gris)

    textes = []

    for detection in resultat:
        texte = detection[1].strip()

        if texte:
            textes.append(texte)

    if textes:
        return " ".join(textes)

    return None