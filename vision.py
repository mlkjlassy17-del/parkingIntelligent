import cv2
import torch
from ultralytics import YOLO

torch.set_num_threads(1)

# Charger le modèle YOLO
model = YOLO("yolov8n.pt")


def detecter_vehicules(image):
    """
    Détecter les voitures, bus et camions.
    Retourne l'image avec les rectangles
    et une liste des images des véhicules.
    """

    results = model(
        image,
        imgsz=320,
        conf=0.35,
        device="cpu",
        verbose=False
    )

    vehicules = []

    for result in results:
        for box in result.boxes:

            classe = int(box.cls[0])

            # 2 = voiture, 5 = bus, 7 = camion
            if classe in [2, 5, 7]:

                x1, y1, x2, y2 = map(
                    int, box.xyxy[0]
                )

                # Limiter les coordonnées à l'image
                h, w = image.shape[:2]
                x1 = max(0, x1)
                y1 = max(0, y1)
                x2 = min(w, x2)
                y2 = min(h, y2)

                # Dessiner rectangle
                cv2.rectangle(
                    image,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    image,
                    "Vehicule detecte",
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

                # Extraire l'image du véhicule
                voiture = image[y1:y2, x1:x2].copy()

                if voiture.size > 0:
                    vehicules.append(voiture)

    return image, vehicules