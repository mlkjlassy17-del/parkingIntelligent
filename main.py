import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import cv2
import os
from datetime import datetime
from PIL import Image, ImageTk

import database
from vision import detecter_vehicules
from ocr import lire_plaque


# =====================================
# CONFIGURATION
# =====================================

root = tk.Tk()
root.title("PARKING INTELLIGENT")
root.geometry("1350x900")
root.minsize(1100, 750)
root.configure(bg="#eef1f6")

BLEU = "#172b55"
BLEU2 = "#24477c"
VERT = "#198754"
ROUGE = "#dc3545"
ORANGE = "#c66a27"
GRIS = "#eef1f6"
BLANC = "#ffffff"

CAPACITE = 20

camera = None
camera_job = None
mode_camera = None

image_actuelle = None
vehicules_actuels = []
photo_camera = None

DB_OK = False

try:
    con = database.connexion()
    con.close()
    DB_OK = True
except Exception as e:
    erreur_db = str(e)


# =====================================
# STYLE
# =====================================

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "Treeview",
    background="white",
    foreground="#222222",
    rowheight=30,
    fieldbackground="white",
    font=("Arial", 10)
)

style.configure(
    "Treeview.Heading",
    background=BLEU2,
    foreground="white",
    font=("Arial", 10, "bold")
)

style.map(
    "Treeview",
    background=[("selected", "#cbdaf0")]
)


# =====================================
# FONCTIONS DATABASE
# =====================================

def obtenir_voitures():

    if not DB_OK:
        return []

    try:
        return database.afficher_voitures()
    except Exception as e:
        messagebox.showerror("Database", str(e))
        return []


def convertir_date(date):

    if not date:
        return None

    if isinstance(date, datetime):
        return date

    try:
        return datetime.strptime(
            str(date),
            "%Y-%m-%d %H:%M:%S"
        )
    except:
        try:
            return datetime.strptime(
                str(date),
                "%Y-%m-%d"
            )
        except:
            return None


def calculer_duree(entree, sortie):

    date_entree = convertir_date(entree)

    if date_entree is None:
        return "-"

    date_sortie = convertir_date(sortie)

    if date_sortie is None:
        date_sortie = datetime.now()

    minutes = int(
        (date_sortie - date_entree).total_seconds() / 60
    )

    return f"{max(0, minutes)} min"


# =====================================
# STATISTIQUES
# =====================================

def actualiser_statistiques():

    voitures = obtenir_voitures()

    total = len(voitures)
    presents = 0
    sorties = 0

    for voiture in voitures:

        if len(voiture) >= 4:

            date_sortie = voiture[3]

            if date_sortie is None:
                presents += 1
            else:
                sorties += 1

    places_libres = max(0, CAPACITE - presents)

    label_total.config(text=str(total))
    label_presents.config(text=str(presents))
    label_sorties.config(text=str(sorties))
    label_libres.config(text=str(places_libres))

    pourcentage = (presents / CAPACITE) * 100

    label_occupation.config(
        text=f"Occupation : {pourcentage:.1f}%  ({presents}/{CAPACITE})"
    )

    barre_occupation["value"] = pourcentage


# =====================================
# HISTORIQUE
# =====================================

def actualiser_historique():

    for ligne in tableau.get_children():
        tableau.delete(ligne)

    voitures = obtenir_voitures()

    for voiture in voitures:

        if len(voiture) < 4:
            continue

        identifiant = voiture[0]
        plaque = voiture[1]
        entree = voiture[2]
        sortie = voiture[3]

        duree = calculer_duree(entree, sortie)

        if sortie is None:
            statut = "Présent"
        else:
            statut = "Sorti"

        tableau.insert(
            "",
            tk.END,
            values=(
                identifiant,
                plaque,
                entree,
                sortie if sortie else "En cours",
                duree,
                statut
            )
        )

    actualiser_statistiques()


# =====================================
# RECHERCHE
# =====================================

def rechercher_voiture():

    recherche = entry_recherche.get().strip().lower()

    if not recherche:
        actualiser_historique()
        return

    for ligne in tableau.get_children():
        tableau.delete(ligne)

    voitures = obtenir_voitures()

    for voiture in voitures:

        if len(voiture) < 4:
            continue

        if recherche in str(voiture[1]).lower():

            entree = voiture[2]
            sortie = voiture[3]

            if sortie is None:
                statut = "Présent"
            else:
                statut = "Sorti"

            tableau.insert(
                "",
                tk.END,
                values=(
                    voiture[0],
                    voiture[1],
                    entree,
                    sortie if sortie else "En cours",
                    calculer_duree(entree, sortie),
                    statut
                )
            )


# =====================================
# ENREGISTREMENT ENTREE
# =====================================

def enregistrer_entree():

    plaque = entry_plaque.get().strip()

    if not plaque:
        messagebox.showwarning(
            "Attention",
            "Entrez un matricule."
        )
        return

    if not DB_OK:
        messagebox.showerror(
            "Database",
            "Connexion impossible."
        )
        return

    try:

        resultat = database.ajouter_entree(plaque)

        if resultat:

            messagebox.showinfo(
                "Entrée",
                "Entrée enregistrée avec succès !"
            )

            entry_plaque.delete(0, tk.END)
            actualiser_historique()

        else:

            messagebox.showwarning(
                "Attention",
                "Cette voiture est déjà dans le parking."
            )

    except Exception as e:
        messagebox.showerror("Erreur", str(e))


# =====================================
# ENREGISTREMENT SORTIE
# =====================================

def enregistrer_sortie():

    plaque = entry_plaque.get().strip()

    if not plaque:
        messagebox.showwarning(
            "Attention",
            "Entrez un matricule."
        )
        return

    if not DB_OK:
        messagebox.showerror(
            "Database",
            "Connexion impossible."
        )
        return

    try:

        resultat = database.ajouter_sortie(plaque)

        if resultat:

            messagebox.showinfo(
                "Sortie",
                "Sortie enregistrée avec succès !"
            )

            entry_plaque.delete(0, tk.END)
            actualiser_historique()

        else:

            messagebox.showwarning(
                "Attention",
                "Aucune entrée active trouvée."
            )

    except Exception as e:
        messagebox.showerror("Erreur", str(e))


# =====================================
# CAMERA
# =====================================

def demarrer_camera():

    global camera, mode_camera

    arreter_camera()

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():

        camera.release()
        camera = None

        messagebox.showerror(
            "Erreur",
            "Impossible d'ouvrir la caméra."
        )
        return

    mode_camera = "camera"

    label_camera_status.config(
        text="CAMÉRA EN DIRECT",
        fg=VERT
    )

    afficher_camera()


def afficher_camera():

    global image_actuelle
    global vehicules_actuels
    global photo_camera
    global camera_job

    if camera is None:
        return

    ret, frame = camera.read()

    if ret:

        image_actuelle = frame.copy()

        try:

            image_affichee, vehicules_actuels = (
                detecter_vehicules(frame.copy())
            )

        except Exception as e:

            print("Erreur détection :", e)

            image_affichee = frame.copy()
            vehicules_actuels = []

        image_rgb = cv2.cvtColor(
            image_affichee,
            cv2.COLOR_BGR2RGB
        )

        image_pil = Image.fromarray(image_rgb)

        image_pil.thumbnail((700, 340))

        photo_camera = ImageTk.PhotoImage(image_pil)

        label_camera.config(
            image=photo_camera,
            text=""
        )

        label_camera.image = photo_camera

    camera_job = root.after(30, afficher_camera)


def arreter_camera():

    global camera
    global camera_job
    global image_actuelle
    global vehicules_actuels
    global mode_camera
    global photo_camera

    if camera_job is not None:

        root.after_cancel(camera_job)
        camera_job = None

    if camera is not None:

        camera.release()
        camera = None

    image_actuelle = None
    vehicules_actuels = []
    mode_camera = None
    photo_camera = None

    label_camera.config(
        image="",
        text="Caméra arrêtée"
    )

    label_camera.image = None

    label_camera_status.config(
        text="CAMÉRA ARRÊTÉE",
        fg=ROUGE
    )


# =====================================
# LIRE PLAQUE
# =====================================

def capturer_plaque():

    if image_actuelle is None:

        messagebox.showwarning(
            "Attention",
            "Démarrez la caméra d'abord."
        )
        return

    if vehicules_actuels:
        image_ocr = vehicules_actuels[0]
    else:
        image_ocr = image_actuelle

    try:

        plaque = lire_plaque(image_ocr)

    except Exception as e:

        messagebox.showerror(
            "Erreur OCR",
            str(e)
        )
        return

    if not plaque:

        messagebox.showwarning(
            "Attention",
            "Aucune plaque détectée."
        )
        return

    plaque = str(plaque).strip()

    # Refuser les symboles seuls
    if not any(c.isdigit() for c in plaque):

        messagebox.showwarning(
            "Attention",
            "Matricule non reconnu."
        )
        return

    entry_plaque.delete(0, tk.END)
    entry_plaque.insert(0, plaque)

    label_matricule.config(
        text="Matricule lu : " + plaque
    )


# =====================================
# DETECTER IMAGE
# =====================================

def detecter_image():

    global image_actuelle
    global vehicules_actuels
    global photo_camera

    chemin = filedialog.askopenfilename(
        title="Choisir une image",
        filetypes=[
            ("Images", "*.jpg *.jpeg *.png *.bmp")
        ]
    )

    if not chemin:
        return

    image = cv2.imread(chemin)

    if image is None:

        messagebox.showerror(
            "Erreur",
            "Impossible de lire cette image."
        )
        return

    image_actuelle = image.copy()

    try:

        image_affichee, vehicules_actuels = (
            detecter_vehicules(image.copy())
        )

    except Exception as e:

        messagebox.showerror(
            "Erreur",
            str(e)
        )
        return

    image_rgb = cv2.cvtColor(
        image_affichee,
        cv2.COLOR_BGR2RGB
    )

    image_pil = Image.fromarray(image_rgb)
    image_pil.thumbnail((700, 340))

    photo_camera = ImageTk.PhotoImage(image_pil)

    label_camera.config(
        image=photo_camera,
        text=""
    )

    label_camera.image = photo_camera

    label_camera_status.config(
        text="IMAGE CHARGÉE",
        fg=VERT
    )


# =====================================
# INTERFACE
# =====================================

# HEADER

header = tk.Frame(
    root,
    bg=BLEU,
    height=65
)

header.pack(fill="x")

tk.Label(
    header,
    text="PARKING INTELLIGENT",
    font=("Arial", 21, "bold"),
    bg=BLEU,
    fg="white"
).pack(side="left", padx=25, pady=15)

tk.Label(
    header,
    text="● ADMINISTRATEUR CONNECTÉ",
    font=("Arial", 10, "bold"),
    bg=BLEU,
    fg="#50d890"
).pack(side="left", padx=20)


# =====================================
# CARTES STATISTIQUES
# =====================================

cadre_stats = tk.Frame(root, bg=GRIS)
cadre_stats.pack(fill="x", padx=15, pady=12)


def creer_carte(parent, titre, couleur):

    cadre = tk.Frame(
        parent,
        bg=BLANC,
        bd=1,
        relief="solid"
    )

    cadre.pack(
        side="left",
        expand=True,
        fill="both",
        padx=5
    )

    tk.Label(
        cadre,
        text=titre,
        bg=BLANC,
        fg="#555555",
        font=("Arial", 10, "bold")
    ).pack(pady=(12, 4))

    valeur = tk.Label(
        cadre,
        text="0",
        bg=BLANC,
        fg=couleur,
        font=("Arial", 25, "bold")
    )

    valeur.pack(pady=(0, 12))

    return valeur


label_total = creer_carte(
    cadre_stats,
    "TOTAL HISTORIQUE",
    BLEU
)

label_presents = creer_carte(
    cadre_stats,
    "VÉHICULES PRÉSENTS",
    VERT
)

label_sorties = creer_carte(
    cadre_stats,
    "VÉHICULES SORTIS",
    ROUGE
)

label_libres = creer_carte(
    cadre_stats,
    "PLACES LIBRES",
    BLEU2
)


# =====================================
# PARTIE CENTRALE
# =====================================

cadre_central = tk.Frame(root, bg=GRIS)
cadre_central.pack(
    fill="both",
    expand=True,
    padx=15,
    pady=5
)


# =====================================
# COLONNE GAUCHE
# =====================================

gauche = tk.Frame(
    cadre_central,
    bg=GRIS,
    width=450
)

gauche.pack(
    side="left",
    fill="y",
    padx=(0, 10)
)

gauche.pack_propagate(False)


# OCCUPATION

tk.Label(
    gauche,
    text="OCCUPATION DU PARKING",
    bg=GRIS,
    fg=BLEU,
    font=("Arial", 13, "bold")
).pack(anchor="w", pady=10)

tk.Label(
    gauche,
    text="Capacité maximale : 20 places",
    bg=GRIS,
    font=("Arial", 10)
).pack(anchor="w")

label_occupation = tk.Label(
    gauche,
    text="Occupation : 0%",
    bg=GRIS,
    fg=BLEU,
    font=("Arial", 11, "bold")
)

label_occupation.pack(anchor="w", pady=8)

barre_occupation = ttk.Progressbar(
    gauche,
    maximum=100,
    length=420,
    mode="determinate"
)

barre_occupation.pack(fill="x", pady=5)


# GESTION MANUELLE

tk.Label(
    gauche,
    text="GESTION MANUELLE ET RECHERCHE",
    bg=GRIS,
    fg=BLEU,
    font=("Arial", 13, "bold")
).pack(anchor="w", pady=(25, 10))

tk.Label(
    gauche,
    text="Matricule",
    bg=GRIS,
    font=("Arial", 10, "bold")
).pack(anchor="w")

entry_plaque = tk.Entry(
    gauche,
    font=("Arial", 13),
    width=40
)

entry_plaque.pack(fill="x", pady=5)


btn_entree = tk.Button(
    gauche,
    text="ENREGISTRER ENTRÉE",
    command=enregistrer_entree,
    bg=VERT,
    fg="white",
    font=("Arial", 10, "bold"),
    pady=8
)

btn_entree.pack(fill="x", pady=3)


btn_sortie = tk.Button(
    gauche,
    text="ENREGISTRER SORTIE",
    command=enregistrer_sortie,
    bg=ORANGE,
    fg="white",
    font=("Arial", 10, "bold"),
    pady=8
)

btn_sortie.pack(fill="x", pady=3)


btn_image = tk.Button(
    gauche,
    text="DÉTECTER UNE IMAGE",
    command=detecter_image,
    bg=BLEU2,
    fg="white",
    font=("Arial", 10, "bold"),
    pady=8
)

btn_image.pack(fill="x", pady=3)


# RECHERCHE

tk.Label(
    gauche,
    text="Recherche matricule",
    bg=GRIS,
    font=("Arial", 10, "bold")
).pack(anchor="w", pady=(20, 5))

entry_recherche = tk.Entry(
    gauche,
    font=("Arial", 12)
)

entry_recherche.pack(fill="x", pady=3)


btn_recherche = tk.Button(
    gauche,
    text="AFFICHER",
    command=rechercher_voiture,
    bg=BLEU2,
    fg="white",
    font=("Arial", 10, "bold"),
    pady=7
)

btn_recherche.pack(fill="x", pady=3)


btn_tout = tk.Button(
    gauche,
    text="TOUT AFFICHER",
    command=actualiser_historique,
    bg="#647da7",
    fg="white",
    font=("Arial", 10, "bold"),
    pady=7
)

btn_tout.pack(fill="x", pady=3)


# =====================================
# COLONNE DROITE : CAMERA
# =====================================

droite = tk.Frame(
    cadre_central,
    bg=GRIS
)

droite.pack(
    side="left",
    fill="both",
    expand=True
)

label_camera_status = tk.Label(
    droite,
    text="CAMÉRA ARRÊTÉE",
    bg=GRIS,
    fg=ROUGE,
    font=("Arial", 12, "bold")
)

label_camera_status.pack(anchor="w", pady=10)


label_matricule = tk.Label(
    droite,
    text="Matricule lu : ---",
    bg=VERT,
    fg="white",
    font=("Arial", 11, "bold"),
    pady=8
)

label_matricule.pack(fill="x", pady=5)


cadre_camera = tk.Frame(
    droite,
    bg="#111827",
    bd=2,
    relief="solid"
)

cadre_camera.pack(
    fill="both",
    expand=True,
    pady=5
)

label_camera = tk.Label(
    cadre_camera,
    text="Caméra arrêtée",
    bg="#111827",
    fg="white",
    font=("Arial", 16, "bold")
)

label_camera.pack(
    fill="both",
    expand=True,
    padx=5,
    pady=5
)


# BOUTONS CAMERA

cadre_boutons_camera = tk.Frame(
    droite,
    bg=GRIS
)

cadre_boutons_camera.pack(
    fill="x",
    pady=8
)

tk.Button(
    cadre_boutons_camera,
    text="DÉMARRER LA CAMÉRA",
    command=demarrer_camera,
    bg=VERT,
    fg="white",
    font=("Arial", 9, "bold"),
    pady=9
).pack(side="left", expand=True, fill="x", padx=3)


tk.Button(
    cadre_boutons_camera,
    text="ARRÊTER LA CAMÉRA",
    command=arreter_camera,
    bg=ROUGE,
    fg="white",
    font=("Arial", 9, "bold"),
    pady=9
).pack(side="left", expand=True, fill="x", padx=3)


tk.Button(
    cadre_boutons_camera,
    text="CAPTURER / LIRE",
    command=capturer_plaque,
    bg=BLEU2,
    fg="white",
    font=("Arial", 9, "bold"),
    pady=9
).pack(side="left", expand=True, fill="x", padx=3)


# =====================================
# HISTORIQUE COMPLET
# =====================================

tk.Label(
    root,
    text="HISTORIQUE DES VÉHICULES",
    bg=GRIS,
    fg=BLEU,
    font=("Arial", 15, "bold")
).pack(anchor="w", padx=20, pady=(12, 5))


colonnes = (
    "ID",
    "MATRICULE",
    "DATE ENTRÉE",
    "DATE SORTIE",
    "DURÉE (MIN)",
    "STATUT"
)

tableau = ttk.Treeview(
    root,
    columns=colonnes,
    show="headings",
    height=7
)

for colonne in colonnes:

    tableau.heading(
        colonne,
        text=colonne
    )

    tableau.column(
        colonne,
        width=180,
        anchor="center"
    )

tableau.pack(
    fill="x",
    padx=20,
    pady=5
)


# =====================================
# BOUTON ACTUALISER
# =====================================

tk.Button(
    root,
    text="ACTUALISER HISTORIQUE",
    command=actualiser_historique,
    bg=BLEU2,
    fg="white",
    font=("Arial", 10, "bold"),
    pady=8
).pack(pady=10)


# =====================================
# FERMER APPLICATION
# =====================================

def fermer_application():

    arreter_camera()
    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    fermer_application
)


# =====================================
# LANCEMENT
# =====================================

if DB_OK:

    actualiser_historique()

else:

    messagebox.showwarning(
        "Database",
        "Base de données non connectée : " + erreur_db
    )


root.mainloop()

