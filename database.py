import mysql.connector
from datetime import datetime


# =========================
# CONNEXION BASE DE DONNEES
# =========================

def connexion():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="bd-mat"
    )


# =========================
# AJOUTER UNE ENTREE
# =========================

def ajouter_entree(plaque):

    con = connexion()
    cur = con.cursor()

    try:
        # Rechercher la voiture
        cur.execute(
            "SELECT id_voiture FROM voitures WHERE plaque = %s",
            (plaque,)
        )

        voiture = cur.fetchone()

        # Ajouter la voiture si elle n'existe pas
        if voiture is None:

            cur.execute("""
                INSERT INTO voitures (plaque, marque, couleur)
                VALUES (%s, %s, %s)
            """, (plaque, "Inconnue", "Inconnue"))

            id_voiture = cur.lastrowid

        else:
            id_voiture = voiture[0]

        # Verifier si la voiture est deja entree
        cur.execute("""
            SELECT id_pointage
            FROM pointage
            WHERE id_voiture = %s
            AND date_sortie IS NULL
        """, (id_voiture,))

        if cur.fetchone():
            return False

        # Enregistrer l'entree
        cur.execute("""
            INSERT INTO pointage
            (id_voiture, date_entree, date_sortie, duree)
            VALUES (%s, %s, NULL, %s)
        """, (
            id_voiture,
            datetime.now(),
            "00:00:00"
        ))

        con.commit()

        return True

    except Exception:
        con.rollback()
        raise

    finally:
        cur.close()
        con.close()


# =========================
# AJOUTER UNE SORTIE
# =========================

def ajouter_sortie(plaque):

    con = connexion()
    cur = con.cursor()

    try:
        # Rechercher l'entree active
        cur.execute("""
            SELECT p.id_pointage
            FROM pointage p
            JOIN voitures v
            ON p.id_voiture = v.id_voiture
            WHERE v.plaque = %s
            AND p.date_sortie IS NULL
            ORDER BY p.date_entree DESC
            LIMIT 1
        """, (plaque,))

        resultat = cur.fetchone()

        if resultat is None:
            return False

        id_pointage = resultat[0]

        # Enregistrer la sortie et calculer la duree
        cur.execute("""
            UPDATE pointage
            SET date_sortie = NOW(),
                duree = TIMEDIFF(NOW(), date_entree)
            WHERE id_pointage = %s
        """, (id_pointage,))

        con.commit()

        return True

    except Exception:
        con.rollback()
        raise

    finally:
        cur.close()
        con.close()


# =========================
# AFFICHER HISTORIQUE
# =========================

def afficher_voitures():

    con = connexion()
    cur = con.cursor()

    try:
        cur.execute("""
            SELECT
                p.id_pointage,
                v.plaque,
                p.date_entree,
                p.date_sortie

            FROM voitures v

            LEFT JOIN pointage p
            ON v.id_voiture = p.id_voiture

            ORDER BY p.id_pointage DESC
        """)

        resultat = cur.fetchall()

        return resultat

    finally:
        cur.close()
        con.close()


# =========================
# TEST CONNEXION
# =========================

if __name__ == "__main__":

    try:
        con = connexion()

        print("Connexion a la base de donnees reussie !")

        con.close()

    except Exception as e:

        print("Erreur de connexion :", e)

