"""
Bilan Sport & Santé — Version Web Cloud (100 % Intervals.icu)
Déployable gratuitement sur Streamlit Community Cloud.
Aucune donnée utilisateur n'est stockée sur le serveur : tout reste en mémoire
le temps de la session du navigateur.
"""

import base64
import hmac
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta

import streamlit as st

# =========================================================
# CONFIGURATION PAGE
# =========================================================
st.set_page_config(
    page_title="Bilan Sport & Santé",
    page_icon="🏃",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# =========================================================
# CONSTANTES
# =========================================================
BASE_URL_API = "https://intervals.icu/api/v1"
DUREE_MIN_ACTIVITE = 60

TRADUCTION_SPORTS = {
    "Run": "Course à pied",
    "TrailRun": "Trail",
    "Ride": "Cyclisme",
    "MountainBikeRide": "VTT",
    "GravelRide": "Gravel",
    "VirtualRide": "Home Trainer",
    "Walk": "Marche à pied",
    "Hike": "Randonnée",
    "Swim": "Natation",
    "WeightTraining": "Renforcement musculaire",
}

SPORTS_ENVOI_INTERVALS = {
    "Course à pied": "Run",
    "Trail": "TrailRun",
    "Home Trainer": "VirtualRide",
    "Vélo / Route": "Ride",
    "VTT": "MountainBikeRide",
    "Gravel": "GravelRide",
    "Randonnée / Marche": "Hike",
    "Natation": "Swim",
    "Renforcement musculaire": "WeightTraining",
}

SPORTS_COURSE = {"Run", "TrailRun"}
SPORTS_PIED = {"Run", "TrailRun", "Walk", "Hike"}
SPORTS_INTERVALLES = {"Run", "TrailRun", "MountainBikeRide"}
MOTS_CLES_VELOTAF = ("trj", "trajet", "vélotaf", "velotaf", "commute")

TRADUCTION_PHASES_CYCLE = {
    "PERIOD": "Phase menstruelle (règles)",
    "FOLLICULAR": "Phase folliculaire",
    "OVULATING": "Ovulation",
    "LUTEAL": "Phase lutéale",
}

GUIDE_SYNTAXE_NOTEBOOKLM = "# Guide de rédaction d'entraînements — Intervals.icu et Garmin Connect (natif)\n\n## Instructions pour l'IA (NotebookLM)\n\nLorsque l'utilisateur demande une séance d'entraînement à exporter vers Garmin Connect (en natif) et/ou Intervals.icu :\n\n1. Base la charge, l'intensité et la durée sur le dernier bilan santé et entraînement disponible (Forme, VFC, sommeil, RPE, fatigue).\n2. Fournis toujours la séance dans un bloc de code brut contenant uniquement la syntaxe structurée, 100 % en français (titres de sections en français : Échauffement, Corps de séance, Blocs, Fractionné, Retour au calme — jamais d'anglais comme Warmup, Main set ou Cooldown ; aucune phrase d'explication ni numéro de citation à l'intérieur du bloc).\n3. Respecte strictement une seule cible par étape (Garmin natif surveille une seule métrique par bloc : Fréquence cardiaque, OU Allure, OU Puissance, OU Cadence). Ne jamais mélanger FC et allure dans une même séance.\n4. Privilégie une seule zone FC par bloc (ex. Z2 HR, Z4 HR) plutôt qu'une double zone (Z1-Z2 HR), car Garmin Connect natif ne sélectionne qu'une seule zone par étape.\n5. Sur Home Trainer, évite les rampes continues (ramp) que Garmin natif ne gère pas en un seul bloc : découpe l'échauffement et le retour au calme en 2 ou 3 paliers courts en watts ou en % FTP.\n6. Termine toujours un bloc de répétitions (Nx) par une ligne vide avant d'écrire la section suivante.\n\n## Syntaxe optimisée Garmin Connect natif et Intervals.icu\n\n### 1. Structure et couleurs des blocs dans Garmin Connect\n\n- Chaque étape commence obligatoirement par un tiret suivi d'un espace (- ).\n- Échauffement (titre sans tiret) : crée un bloc Échauffement (rouge).\n- Corps de séance / Blocs / Fractionné (titre sans tiret) : crée des blocs d'intervalle (bleu).\n- Répétitions : ajouter Nx à la fin du titre de section (ex. Blocs seuil 3x ou Fractionné 8x), puis laisser impérativement une ligne vide après la dernière étape du bloc répété. Cela crée un cadre Répéter X fois dans Garmin Connect.\n- Récupération dans un bloc répété : utiliser Z1 (ou le mot récup) pour générer automatiquement un bloc Récupération (gris), par exemple - 3m Z1 HR.\n- Retour au calme (titre sans tiret) : crée un bloc Retour au calme (vert).\n\n### 2. Durées, distances et bouton Circuit (Lap)\n\n- **Durées :** utiliser uniquement h, m et s (jamais min). Exemples : 30s, 3m, 15m, 1h, 1h15m, 1m30s.\n- **Distances :** utiliser mtr pour les mètres et km pour les kilomètres avec un point décimal (jamais de virgule). Exemples : 200mtr, 400mtr, 1km, 1.5km. Attention : 400m signifie 400 minutes et non 400 mètres.\n- **Validation manuelle par bouton Circuit (Lap) :**\n  - Étape libre jusqu'à appui sur Lap (idéal en trail avant une côte) : ne pas indiquer de durée ni de distance (ex. - Z2 HR).\n  - Rappel manuel en fin d'étape chronométrée : ajouter press lap en fin de ligne (ex. - 15m Z2 HR press lap).\n\n### 3. Cibles par discipline (une seule cible par étape)\n\n- **Course à pied et Trail (recommandé en Fréquence Cardiaque) :**\n  - Zones FC uniques (recommandé) : Z1 HR, Z2 HR, Z3 HR, Z4 HR, Z5 HR (l'abréviation FC est aussi reconnue en natif Garmin, mais HR assure la double compatibilité Intervals.icu).\n  - Plage de zones (si nécessaire) : Z1-Z2 HR (Garmin natif règle la zone haute Z2 et inscrit Z1-Z2 HR en note sur le bloc).\n- **Course à pied sur piste ou route (en Allure) :**\n  - Indiquer toujours une allure explicite en min/km (ne pas utiliser Z4 Pace seul pour Garmin natif) : 5:10-5:25/km Pace ou 5:30/km Pace (une allure unique applique automatiquement une tolérance de ±3 %).\n- **Home Trainer et Vélo (en Puissance) :**\n  - Watts fixes ou plage (recommandé en mode ERG) : 150W, 180-200W (une valeur unique applique automatiquement une tolérance de ±5 %).\n  - Pourcentage FTP : 60%, 88-92%, 105% (converti automatiquement en zone puissance Garmin Z1 à Z7 avec le pourcentage inscrit en note).\n  - Zones de puissance : Z1 à Z7 (sans HR ni Pace).\n  - Cadence seule (uniquement s'il n'y a pas de cible de puissance) : 85-95rpm.\n\n## Modèles de référence validés (100 % français)\n\n### Modèle 1 — Trail / Course à pied au seuil (Fréquence cardiaque)\n\nÉchauffement\n- 15m Z2 HR\n\nBlocs seuil 3x\n- 8m Z4 HR\n- 3m Z1 HR\n\nRetour au calme\n- 10m Z1 HR\n\n### Modèle 2 — Fractionné court ou piste (Allure explicite)\n\nÉchauffement\n- 15m 6:00-6:20/km Pace press lap\n\nFractionné 8x\n- 400mtr 4:20-4:35/km Pace\n- 1m30s 6:30-7:00/km Pace\n\nRetour au calme\n- 10m 6:15-6:45/km Pace\n\n### Modèle 3 — Home Trainer Sweet Spot en paliers (Puissance Watts)\n\nÉchauffement\n- 4m 110W\n- 4m 130W\n- 4m 150W\n\nCorps de séance 3x\n- 10m 175-185W\n- 4m 110W\n\nRetour au calme\n- 5m 130W\n- 5m 100W\n\n### Modèle 4 — Sortie longue Trail progressive avec côtes libres (Bouton Lap)\n\nÉchauffement\n- 20m Z2 HR\n\nCôtes libres 5x\n- Z4 HR\n- 3m Z1 HR\n\nRetour au calme\n- 15m Z2 HR"

OPTIONS_SUIVI_CYCLE = [
    "Ne pas intégrer",
    "Cycle naturel régulier",
    "Cycle irrégulier",
    "Contraception hormonale",
    "Périménopause / Ménopause",
]


# =========================================================
# OUTILS DE FORMATAGE & API INTERVALS.ICU
# =========================================================
def slugify(texte):
    s = (texte or "athlete").strip().lower()
    remplacements = {
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "à": "a", "â": "a", "ä": "a",
        "î": "i", "ï": "i", "ô": "o", "ö": "o",
        "ù": "u", "û": "u", "ü": "u", "ç": "c",
    }
    for k, v in remplacements.items():
        s = s.replace(k, v)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s or "athlete"


def requete_api(url_complete, api_key):
    cle_propre = api_key.strip()
    jeton = base64.b64encode(f"API_KEY:{cle_propre}".encode("utf-8")).decode("utf-8")
    req = urllib.request.Request(
        url_complete,
        headers={
            "Authorization": f"Basic {jeton}",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def formater_duree(secondes):
    if not secondes:
        return "00:00:00"
    secondes = int(round(secondes))
    h, reste = divmod(secondes, 3600)
    m, s = divmod(reste, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def formater_duree_courte(secondes):
    if not secondes or secondes <= 0:
        return "0s"
    secondes = int(round(secondes))
    h, reste = divmod(secondes, 3600)
    m, s = divmod(reste, 60)
    if h > 0:
        return f"{h}h{m:02d}m"
    if m >= 5:
        return f"{m}m"
    if m > 0:
        return f"{m}m{s:02d}s" if s > 0 else f"{m}m"
    return f"{s}s"


def formater_sommeil(secondes):
    if not secondes:
        return None
    secondes = int(round(secondes))
    h, reste = divmod(secondes, 3600)
    m = reste // 60
    return f"{h}h{m:02d}"


def formater_allure(vitesse_ms):
    if not vitesse_ms or vitesse_ms <= 0:
        return None
    sec_par_km = int(round(1000.0 / vitesse_ms))
    m, s = divmod(sec_par_km, 60)
    return f"{m}:{s:02d}/km"


def formater_zones(zone_times):
    if not zone_times or not isinstance(zone_times, list):
        return None
    morceaux = []
    for idx, z in enumerate(zone_times, start=1):
        if isinstance(z, dict):
            nom = z.get("id") or f"Z{idx}"
            secs = z.get("secs") or 0
        elif isinstance(z, (int, float)):
            nom = f"Z{idx}"
            secs = z
        else:
            continue
        if secs >= 30:
            morceaux.append(f"{nom}: {formater_duree_courte(secs)}")
    return " | ".join(morceaux) if morceaux else None


def est_velotaf(act):
    if act.get("commute") is True:
        return True
    titre_min = (act.get("name") or "").lower()
    return any(mot in titre_min for mot in MOTS_CLES_VELOTAF)


def normaliser_rpe(val):
    if val is None or val == "":
        return None
    try:
        num = float(val)
        if num <= 0:
            return None
        if num > 10:
            num = num / 10.0
        rpe_int = int(round(num))
        return rpe_int if 1 <= rpe_int <= 10 else None
    except (ValueError, TypeError):
        return None


def normaliser_feeling(val):
    if val is None or val == "":
        return None
    try:
        num = float(val)
        if num <= 0:
            return None
        if num > 5:
            num = round(num / 25.0) + 1 if num <= 20 else round(num / 20.0)
        feel_int = int(round(num))
        return feel_int if 1 <= feel_int <= 5 else None
    except (ValueError, TypeError):
        return None


def recuperer_ressenti_seance(act, api_key):
    rpe = normaliser_rpe(act.get("icu_rpe"))
    feel = normaliser_feeling(act.get("feel"))

    if (rpe is None or feel is None) and act.get("id") and ("icu_rpe" not in act or "feel" not in act):
        try:
            detail = requete_api(f"{BASE_URL_API}/activity/{act['id']}", api_key)
            if isinstance(detail, dict):
                if rpe is None:
                    rpe = normaliser_rpe(detail.get("icu_rpe"))
                if feel is None:
                    feel = normaliser_feeling(detail.get("feel"))
        except Exception:
            pass

    rpe_txt = f"{rpe}/10" if rpe is not None else "Non renseigné"
    feel_txt = f"{feel}/5" if feel is not None else "Non renseigné"
    return f"RPE : {rpe_txt} | Forme : {feel_txt}"


def recuperer_intervalles_travail(act_id, sport_en, api_key):
    try:
        data = requete_api(f"{BASE_URL_API}/activity/{act_id}/intervals", api_key)
    except Exception:
        return []

    liste_brute = data.get("icu_intervals") if isinstance(data, dict) else None
    if not liste_brute:
        return []

    blocs = []
    for itv in liste_brute:
        if itv.get("type") != "WORK":
            continue
        duree = itv.get("elapsed_time") or itv.get("moving_time") or 0
        if duree < 15:
            continue

        infos = [formater_duree_courte(duree)]
        dist = itv.get("distance") or 0
        if dist >= 100:
            infos.append(f"{dist / 1000:.2f} km".replace(".", ","))

        if sport_en in SPORTS_COURSE:
            allure = formater_allure(itv.get("average_speed"))
            if allure:
                infos.append(allure)
        else:
            vitesse = itv.get("average_speed")
            if vitesse and vitesse > 0:
                infos.append(f"{vitesse * 3.6:.1f} km/h".replace(".", ","))

        if itv.get("average_watts"):
            infos.append(f"{int(round(itv['average_watts']))} W")
        if itv.get("average_heartrate"):
            infos.append(f"FC {int(round(itv['average_heartrate']))}")

        blocs.append(" ".join(infos))

    if len(blocs) > 12:
        return blocs[:12] + [f"(+{len(blocs) - 12} autres blocs)"]
    return blocs



def verifier_connexion_intervals(athlete_id, api_key):
    """Vérifie la clé API Intervals.icu et détecte les connexions montres/plateformes actives."""
    athlete_id = (athlete_id or "0").strip() or "0"
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("Saisissez votre clé API Intervals.icu avant de tester.")

    try:
        data = requete_api(f"{BASE_URL_API}/athlete/{athlete_id}", api_key)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Clé API ou Athlete ID invalide (HTTP {e.code} : {e.reason}).")
    except Exception as e:
        raise RuntimeError(f"Erreur réseau Intervals.icu : {e}")

    if not isinstance(data, dict):
        raise RuntimeError("Réponse inattendue d'Intervals.icu.")

    plateformes = []
    envoi_auto = []
    if data.get("icu_garmin_health") or data.get("icu_garmin_sync_activities") or data.get("garmin_id"):
        plateformes.append("Garmin Connect")
    if data.get("icu_garmin_upload_workouts"):
        envoi_auto.append("Garmin")
    if data.get("coros_sync_activities") or data.get("coros_id"):
        plateformes.append("COROS")
    if data.get("coros_upload_workouts"):
        envoi_auto.append("COROS")
    if data.get("suunto_sync_activities") or data.get("suunto_user_id"):
        plateformes.append("Suunto")
    if data.get("suunto_upload_workouts"):
        envoi_auto.append("Suunto")
    if data.get("polar_sync_activities") or data.get("polar_user_id"):
        plateformes.append("Polar Flow")
    if data.get("wahoo_sync_activities") or data.get("wahoo_user_id"):
        plateformes.append("Wahoo")
    if data.get("strava_authorized") or data.get("strava_id"):
        plateformes.append("Strava")

    return {
        "nom": (data.get("name") or "").strip() or "Athlète",
        "id": data.get("id") or athlete_id,
        "plateformes": plateformes,
        "envoi_auto": envoi_auto,
    }


def recuperer_prochaines_courses_intervals(athlete_id, api_key, nb_jours_futur=365):
    """Récupère les courses planifiées (RACE_A, RACE_B, RACE_C) dans le calendrier Intervals.icu."""
    athlete_id = (athlete_id or "0").strip() or "0"
    api_key = (api_key or "").strip()
    if not api_key:
        return []

    auj = date.today()
    date_deb = auj.isoformat()
    date_fin = (auj + timedelta(days=int(nb_jours_futur))).isoformat()
    try:
        events = requete_api(f"{BASE_URL_API}/athlete/{athlete_id}/events?oldest={date_deb}&newest={date_fin}", api_key)
    except Exception:
        return []

    if not isinstance(events, list):
        return []

    labels_cat = {"RACE_A": "Course A", "RACE_B": "Course B", "RACE_C": "Course C"}
    courses = []
    for ev in events:
        if not isinstance(ev, dict):
            continue
        cat = (ev.get("category") or "").upper()
        if cat not in labels_cat:
            continue
        d_raw = (ev.get("start_date_local") or "")[:10]
        if len(d_raw) != 10:
            continue
        try:
            d_obj = datetime.strptime(d_raw, "%Y-%m-%d").date()
        except ValueError:
            continue
        j_restants = (d_obj - auj).days
        if j_restants < 0:
            continue
        dist_m = ev.get("distance") or 0
        dist_km = round(dist_m / 1000.0, 1) if dist_m and dist_m >= 500 else None
        courses.append({
            "date": d_raw,
            "jours": j_restants,
            "categorie": cat,
            "categorie_label": labels_cat[cat],
            "nom": (ev.get("name") or "Course").strip(),
            "sport": TRADUCTION_SPORTS.get(ev.get("type", ""), ev.get("type") or ""),
            "distance_km": dist_km,
        })

    courses.sort(key=lambda c: (c["date"], c["categorie"]))
    return courses[:8]


def mettre_a_jour_ressenti_activite_intervals(activity_id, api_key, rpe=None, feel=None):
    """Met à jour le RPE (1-10) et/ou la note de forme (1-5) d'une activité dans Intervals.icu."""
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("Clé API Intervals.icu manquante.")
    if not activity_id:
        raise ValueError("Identifiant d'activité manquant.")

    payload = {}
    if rpe is not None and 1 <= int(rpe) <= 10:
        payload["icu_rpe"] = int(rpe)
    if feel is not None and 1 <= int(feel) <= 5:
        payload["feel"] = int(feel)
    if not payload:
        raise ValueError("Sélectionnez au moins un RPE ou une note de forme.")

    jeton = base64.b64encode(f"API_KEY:{api_key}".encode("utf-8")).decode("utf-8")
    url = f"{BASE_URL_API}/activity/{activity_id}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Basic {jeton}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            brut = resp.read().decode("utf-8")
            return json.loads(brut) if brut else {}
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="ignore").strip()
        except Exception:
            pass
        raise RuntimeError(f"Erreur mise à jour activité (HTTP {e.code}) : {detail or e.reason}")


def analyser_seance_intervals(texte):
    """Vérifie la syntaxe d'une séance avant envoi : durée estimée, blocs, étapes et alertes."""
    propre = nettoyer_bloc_notebooklm(texte)
    if not propre:
        return {
            "valide": False,
            "nb_blocs": 0,
            "nb_etapes": 0,
            "duree_totale_sec": 0,
            "distance_totale_m": 0,
            "a_etapes_libres": False,
            "avertissements": ["La zone de séance est vide."],
        }

    avertissements = []
    lignes = propre.splitlines()
    nb_blocs = 0
    nb_etapes = 0
    duree_totale_sec = 0
    distance_totale_m = 0
    a_etapes_libres = False

    repeat_mult = 1
    dans_bloc = False

    for ligne_brute in lignes:
        ligne = ligne_brute.strip()
        if not ligne:
            repeat_mult = 1
            dans_bloc = False
            continue

        if _RE_ETAPE_INTERVALS.match(ligne) or ligne.startswith("- "):
            if not dans_bloc:
                nb_blocs += 1
                dans_bloc = True
            nb_etapes += repeat_mult
            corps = re.sub(r"^\s*[-*•]\s+", "", ligne).strip()

            # Détection 'min' au lieu de 'm'
            if re.search(r"\b\d+\s*min\b", corps, flags=re.IGNORECASE):
                avertissements.append(f"Utilisez « m » au lieu de « min » : {ligne}")

            # Détection virgule décimale dans distance
            if re.search(r"\b\d+,\d+\s*(?:km|mtr)\b", corps, flags=re.IGNORECASE):
                avertissements.append(f"Utilisez un point décimal (ex. 1.5km) au lieu d'une virgule : {ligne}")

            # Détection 400m (minutes) au lieu de 400mtr (mètres)
            m_amb = re.match(r"^(\d{3,4})m\b(?!tr)", corps, flags=re.IGNORECASE)
            if m_amb and int(m_amb.group(1)) >= 100:
                avertissements.append(
                    f"Attention : « {m_amb.group(1)}m » signifie {m_amb.group(1)} minutes (utilisez « {m_amb.group(1)}mtr » pour des mètres)."
                )

            # Détection rampe (non native Garmin)
            if re.search(r"\bramp\b", corps, flags=re.IGNORECASE):
                avertissements.append("Mot-clé « ramp » détecté (OK pour Intervals.icu, mais préférez des paliers courts pour Garmin natif).")

            # Détection double cible (ex. HR + Pace ou HR + Watts)
            cibles_trouvees = []
            if re.search(r"\bZ[1-5](?:\s*-\s*Z?[1-5])?\s*(?:HR|FC)\b", corps, flags=re.IGNORECASE):
                cibles_trouvees.append("FC")
            if re.search(r"\b\d{1,2}:\d{2}(?:\s*-\s*\d{1,2}:\d{2})?\s*/km\b", corps, flags=re.IGNORECASE):
                cibles_trouvees.append("Allure")
            if re.search(r"\b\d{2,4}(?:\s*-\s*\d{2,4})?\s*W\b", corps, flags=re.IGNORECASE):
                cibles_trouvees.append("Puissance")
            if len(cibles_trouvees) > 1:
                avertissements.append(f"Double cible détectée ({' + '.join(cibles_trouvees)}) sur une même étape : {ligne}")

            # Calcul durée ou distance
            m_d = re.match(r"^(\d+(?:\.\d+)?)\s*(km|mtr)\b", corps, flags=re.IGNORECASE)
            if m_d:
                val = float(m_d.group(1))
                unite = m_d.group(2).lower()
                distance_totale_m += int(round((val * 1000.0 if unite == "km" else val) * repeat_mult))
            else:
                m_h = re.match(r"^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?\b", corps, flags=re.IGNORECASE)
                if m_h and any(m_h.groups()):
                    sec = int(m_h.group(1) or 0) * 3600 + int(m_h.group(2) or 0) * 60 + int(m_h.group(3) or 0)
                    duree_totale_sec += sec * repeat_mult
                else:
                    a_etapes_libres = True
        else:
            if re.search(r"\b(warmup|warm\s*up|main\s*set|cooldown|cool\s*down)\b", ligne, flags=re.IGNORECASE):
                avertissements.append(f"Titre en anglais détecté (« {ligne} ») : préférez le français.")
            nb_blocs += 1
            dans_bloc = True
            m_rep = re.search(r"\b(\d+)\s*x\s*$", ligne, flags=re.IGNORECASE)
            repeat_mult = int(m_rep.group(1)) if (m_rep and int(m_rep.group(1)) > 1) else 1

    if nb_etapes == 0:
        avertissements.append("Aucune étape détectée (chaque étape doit commencer par « - »).")

    # Dédupliquer en conservant l'ordre
    avertissements = list(dict.fromkeys(avertissements))
    return {
        "valide": nb_etapes > 0,
        "nb_blocs": nb_blocs,
        "nb_etapes": nb_etapes,
        "duree_totale_sec": duree_totale_sec,
        "distance_totale_m": distance_totale_m,
        "a_etapes_libres": a_etapes_libres,
        "avertissements": avertissements,
    }


_JOURS_FR_MAP = {
    "lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3,
    "vendredi": 4, "samedi": 5, "dimanche": 6,
}


def _deviner_sport_depuis_texte(titre, contenu):
    txt = f"{titre} {contenu}".lower()
    if any(k in txt for k in ("home trainer", "home-trainer", "tacx", "zwift", "erg", "sweet spot", "w\n", " w", "watt", "% ftp")):
        return "Home Trainer"
    if any(k in txt for k in ("vtt", "mountain bike", "xc")):
        return "VTT"
    if "gravel" in txt:
        return "Gravel"
    if any(k in txt for k in ("vélo", "velo", "cyclisme", "route vélo", "sortie vélo")):
        return "Vélo / Route"
    if any(k in txt for k in ("trail", "côtes", "cotes", "dénivelé", "d+")):
        return "Trail"
    if any(k in txt for k in ("natation", "piscine", "nage", "crawl")):
        return "Natation"
    if any(k in txt for k in ("renforcement", "musculation", "ppg", "gainage")):
        return "Renforcement musculaire"
    if any(k in txt for k in ("randonnée", "rando", "marche")):
        return "Randonnée / Marche"
    return "Course à pied"


def _resoudre_date_entete(entete, date_ref):
    # 1. Date ISO explicite AAAA-MM-JJ
    m_iso = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", entete)
    if m_iso:
        try:
            return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
        except ValueError:
            pass

    # 2. Date FR JJ/MM/AAAA ou JJ/MM
    m_fr = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(20\d{2}))?\b", entete)
    if m_fr:
        jj, mm = int(m_fr.group(1)), int(m_fr.group(2))
        aaaa = int(m_fr.group(3)) if m_fr.group(3) else date_ref.year
        try:
            cand = date(aaaa, mm, jj)
            if not m_fr.group(3) and (cand - date_ref).days < -15:
                cand = date(aaaa + 1, mm, jj)
            return cand
        except ValueError:
            pass

    # 3. Jour de la semaine (Lundi..Dimanche) -> prochaine occurrence à partir de date_ref
    ent_min = entete.lower()
    for j_nom, j_idx in _JOURS_FR_MAP.items():
        if re.search(rf"\b{j_nom}\b", ent_min):
            delta = (j_idx - date_ref.weekday()) % 7
            return date_ref + timedelta(days=delta)
    return None


def parser_plan_semaine(texte, date_reference=None):
    """Extrait plusieurs séances (date, sport, titre, contenu) depuis un plan hebdomadaire NotebookLM."""
    brut = (texte or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not brut:
        return []

    date_ref = date_reference or date.today()
    re_header = re.compile(
        r"^\s*(?:#{1,6}\s*|\*\*)?(?:(?:Lundi|Mardi|Mercredi|Jeudi|Vendredi|Samedi|Dimanche)\b|"
        r"20\d{2}-\d{2}-\d{2}\b|\d{1,2}/\d{1,2}(?:/20\d{2})?\b|Séance\s*\d+\b|Seance\s*\d+\b|Jour\s*\d+\b)",
        re.IGNORECASE,
    )

    blocs = []
    entete_courante = None
    lignes_courantes = []

    for ligne in brut.splitlines():
        l_strip = ligne.strip()
        if re_header.match(l_strip) and not l_strip.startswith("- "):
            if entete_courante is not None and lignes_courantes:
                blocs.append((entete_courante, "\n".join(lignes_courantes)))
            entete_courante = l_strip
            lignes_courantes = []
        else:
            if entete_courante is not None:
                lignes_courantes.append(ligne)

    if entete_courante is not None and lignes_courantes:
        blocs.append((entete_courante, "\n".join(lignes_courantes)))

    seances = []
    derniere_date = date_ref
    for idx, (entete_brut, corps_brut) in enumerate(blocs):
        desc = nettoyer_bloc_notebooklm(corps_brut)
        if not desc or not any(_RE_ETAPE_INTERVALS.match(l) or l.strip().startswith("- ") for l in desc.splitlines()):
            continue

        ent_propre = re.sub(r"^[#*•\-\s]+", "", entete_brut).strip()
        ent_propre = re.sub(r"\*\*", "", ent_propre).strip()
        ent_propre = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", ent_propre).strip()

        d_trouvee = _resoudre_date_entete(ent_propre, date_ref if idx == 0 else derniere_date)
        if d_trouvee is None:
            d_trouvee = date_ref + timedelta(days=idx)
        derniere_date = d_trouvee

        # Extraire un titre propre après le séparateur (:, —, -)
        titre = re.sub(
            r"^(?:Lundi|Mardi|Mercredi|Jeudi|Vendredi|Samedi|Dimanche|Séance\s*\d+|Seance\s*\d+|Jour\s*\d+)"
            r"(?:\s*\([^)]*\)|\s+\d{1,2}/\d{1,2}(?:/20\d{2})?|\s+20\d{2}-\d{2}-\d{2})?\s*[:—–\-]?\s*",
            "",
            ent_propre,
            flags=re.IGNORECASE,
        ).strip()
        if not titre:
            titre = ent_propre or f"Séance {idx + 1}"

        sport = _deviner_sport_depuis_texte(titre, desc)
        seances.append({
            "date": d_trouvee,
            "sport": sport,
            "nom": titre,
            "description": desc,
        })

    return seances


# =========================================================
# GÉNÉRATION DU BILAN (100 % INTERVALS.ICU)
# =========================================================
def generer_bilan_intervals(
    nom,
    athlete_id,
    api_key,
    nb_jours=30,
    inclure_intervalles=True,
    inclure_cycle=False,
    ressenti=None,
    progress_cb=None,
):
    ressenti = ressenti or {}
    athlete_id = (athlete_id or "0").strip() or "0"
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("La clé API Intervals.icu est obligatoire.")

    aujourd_hui = date.today()
    date_debut = (aujourd_hui - timedelta(days=int(nb_jours))).isoformat()
    date_fin = aujourd_hui.isoformat()
    base_url_athlete = f"{BASE_URL_API}/athlete/{athlete_id}"

    if progress_cb:
        progress_cb(15, "Récupération des données de santé Intervals.icu...")

    try:
        donnees_sante = requete_api(f"{base_url_athlete}/wellness?oldest={date_debut}&newest={date_fin}", api_key)
        if progress_cb:
            progress_cb(40, "Récupération des activités Intervals.icu...")
        donnees_activites = requete_api(f"{base_url_athlete}/activities?oldest={date_debut}&newest={date_fin}", api_key)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Erreur API Intervals.icu (HTTP {e.code} : {e.reason}). Vérifiez votre clé API et votre Athlete ID.")
    except Exception as e:
        raise RuntimeError(f"Erreur réseau Intervals.icu : {e}")

    journal = {}
    for jour in donnees_sante:
        date_jour = jour.get("id")
        if not date_jour:
            continue

        sante = {}
        if jour.get("ctl") is not None and jour.get("atl") is not None:
            ctl = round(jour["ctl"], 1)
            atl = round(jour["atl"], 1)
            forme = round(ctl - atl, 1)
            sante["Charge (Fitness / Fatigue / Forme)"] = f"{ctl} / {atl} / {forme:+}"
        if jour.get("restingHR") is not None:
            sante["FC Repos (bpm)"] = int(round(jour["restingHR"]))
        if jour.get("avgSleepingHR") is not None:
            sante["FC sommeil moy. (bpm)"] = int(round(jour["avgSleepingHR"]))
        if jour.get("hrv") is not None:
            sante["VFC nocturne"] = f"{round(jour['hrv'], 1)} ms"
        hrv_sdnn = jour.get("hrvSDNN") if jour.get("hrvSDNN") is not None else jour.get("hrv_sdnn")
        if hrv_sdnn is not None:
            sante["VFC SDNN"] = f"{round(hrv_sdnn, 1)} ms"

        duree_sommeil = None
        if jour.get("sleepSecs"):
            duree_sommeil = formater_sommeil(jour["sleepSecs"])
        elif jour.get("sleepHours"):
            duree_sommeil = formater_sommeil(jour["sleepHours"] * 3600)
        if duree_sommeil:
            score = jour.get("sleepScore")
            sante["Sommeil"] = f"{duree_sommeil} (Score: {int(round(score))}/100)" if score is not None else duree_sommeil

        if jour.get("sleepQuality") is not None:
            sante["Qualité ressentie du sommeil"] = f"{jour['sleepQuality']}/4"
        if jour.get("soreness") is not None:
            sante["Courbatures / Fatigue musculaire"] = f"{jour['soreness']}/4"
        if jour.get("spO2") is not None:
            sante["SpO2 (%)"] = f"{round(jour['spO2'], 2)} %"
        if jour.get("respiration") is not None:
            sante["Respiration (rpm)"] = round(jour["respiration"], 2)

        bb_max = jour.get("BodyBatteryMax")
        bb_min = jour.get("BodyBatteryMin")
        if bb_max is not None or bb_min is not None:
            bb_parts = []
            if bb_max is not None:
                bb_parts.append(f"Max: {int(round(bb_max))}")
            if bb_min is not None:
                bb_parts.append(f"Min: {int(round(bb_min))}")
            sante["Body Battery"] = " | ".join(bb_parts)

        etages = next(
            (jour.get(k) for k in ("floors", "floorsClimbed", "FloorsClimbed", "etages") if jour.get(k) is not None),
            None,
        )
        if etages is not None:
            sante["Étages gravis"] = int(round(etages))
        if jour.get("weight") is not None:
            sante["Poids (kg)"] = f"{round(jour['weight'], 1)} kg"
        if jour.get("steps"):
            sante["Nombre de pas"] = int(jour["steps"])
        if jour.get("vo2max") is not None:
            sante["VO2 Max"] = round(jour["vo2max"], 1)
        if inclure_cycle:
            phase_conf = jour.get("menstrualPhase")
            phase_pred = jour.get("menstrualPhasePredicted")
            if phase_conf:
                p_fr = TRADUCTION_PHASES_CYCLE.get(str(phase_conf).upper(), str(phase_conf))
                sante["Cycle menstruel"] = p_fr
            elif phase_pred:
                p_fr = TRADUCTION_PHASES_CYCLE.get(str(phase_pred).upper(), str(phase_pred))
                sante["Cycle menstruel"] = f"{p_fr} (estimée)"

        if sante:
            journal.setdefault(date_jour, {"sante": {}, "activites": []})
            journal[date_jour]["sante"].update(sante)

    total_acts = max(len(donnees_activites), 1)
    for idx, act in enumerate(donnees_activites, start=1):
        if progress_cb:
            pct = 45 + int((idx / total_acts) * 45)
            progress_cb(pct, f"Analyse des activités ({idx}/{len(donnees_activites)})...")

        date_brute = act.get("start_date_local", "")
        if len(date_brute) < 10:
            continue
        duree_sec = act.get("moving_time") or act.get("elapsed_time") or 0
        if duree_sec < DUREE_MIN_ACTIVITE:
            continue

        date_jour = date_brute[:10]
        sport_en = act.get("type", "Inconnu")
        sport_fr = TRADUCTION_SPORTS.get(sport_en, sport_en)
        titre = act.get("name") or sport_fr
        dist_km = round((act.get("distance") or 0) / 1000, 2)
        dist_str = f"{dist_km:.2f}".replace(".", ",")
        duree = formater_duree(duree_sec)
        dplus = int(round(act.get("total_elevation_gain") or 0))
        charge = int(round(act["icu_training_load"])) if act.get("icu_training_load") else None
        fc_moy = int(round(act["average_heartrate"])) if act.get("average_heartrate") else "--"

        journal.setdefault(date_jour, {"sante": {}, "activites": []})

        if est_velotaf(act):
            journal[date_jour]["activites"].append({
                "compact": True,
                "titre": titre,
                "dist": dist_str,
                "temps": duree,
                "dplus": dplus,
                "fc_moy": fc_moy,
                "charge": charge,
            })
            continue

        fc_max = int(round(act["max_heartrate"])) if act.get("max_heartrate") else None
        fc_str = f"{fc_moy} (max {fc_max})" if fc_max else str(fc_moy)

        puiss_moy = int(round(act.get("icu_average_watts") or act.get("average_watts") or 0)) or None
        puiss_np = int(round(act.get("icu_weighted_avg_watts") or 0)) or None
        decouplage = round(act["decoupling"], 1) if act.get("decoupling") is not None else None
        ef = round(act["icu_efficiency_factor"], 2) if act.get("icu_efficiency_factor") else None
        vi = round(act["icu_variability_index"], 2) if act.get("icu_variability_index") else None

        intensite = act.get("icu_intensity")
        if_str = None
        if intensite is not None:
            if_val = intensite * 100 if intensite <= 2.5 else intensite
            if_str = f"{round(if_val)}%"

        extras = []
        if sport_en in SPORTS_COURSE:
            allure = formater_allure(act.get("average_speed"))
            if allure:
                extras.append(f"Allure: {allure}")
            gap = formater_allure(act.get("gap"))
            if gap:
                extras.append(f"GAP (ajustée pente): {gap}")
        else:
            vitesse = act.get("average_speed")
            if vitesse and vitesse > 0:
                extras.append(f"Vitesse moy: {vitesse * 3.6:.1f} km/h".replace(".", ","))

        if puiss_moy:
            p_txt = f"{puiss_moy} W"
            if puiss_np and puiss_np != puiss_moy:
                p_txt += f" (NP {puiss_np} W)"
            extras.append(f"Puissance: {p_txt}")
        if charge:
            extras.append(f"Charge: {charge}")
        if if_str:
            extras.append(f"IF: {if_str}")
        if ef:
            extras.append(f"EF: {ef}")
        if vi and sport_en not in SPORTS_COURSE:
            extras.append(f"VI: {vi}")
        if decouplage is not None:
            extras.append(f"Dérive cardiaque: {decouplage} %")

        if act.get("average_cadence"):
            cad = act["average_cadence"]
            if sport_en in SPORTS_COURSE and cad < 120:
                cad = cad * 2
            elif sport_en in {"Walk", "Hike"} and cad < 85:
                cad = cad * 2
            unite_cad = "ppm" if sport_en in SPORTS_PIED else "rpm"
            extras.append(f"Cadence: {int(round(cad))} {unite_cad}")
        if act.get("average_stride"):
            extras.append(f"Foulée: {round(act['average_stride'], 2)} m")

        ressenti_seance = recuperer_ressenti_seance(act, api_key)
        zones_fc = formater_zones(act.get("icu_hr_zone_times"))
        zones_p = formater_zones(act.get("icu_zone_times"))

        blocs_travail = []
        if inclure_intervalles and sport_en in SPORTS_INTERVALLES and act.get("id"):
            blocs_travail = recuperer_intervalles_travail(act["id"], sport_en, api_key)

        journal[date_jour]["activites"].append({
            "compact": False,
            "type": sport_fr,
            "titre": titre,
            "dist": dist_str,
            "temps": duree,
            "dplus": dplus,
            "fc": fc_str,
            "ressenti": ressenti_seance,
            "extras": extras,
            "zones_fc": zones_fc,
            "zones_p": zones_p,
            "intervalles": blocs_travail,
        })

    if progress_cb:
        progress_cb(95, "Mise en forme du bilan...")

    dates_triees = sorted(journal.keys(), reverse=True)
    horodatage_creation = datetime.now().strftime("%d/%m/%Y à %H:%M")
    nom_affiche = (nom or "Athlète").strip() or "Athlète"

    prochaines_courses = recuperer_prochaines_courses_intervals(athlete_id, api_key)

    lignes_md = [
        f"# Journal Quotidien : Santé et Entraînement — {nom_affiche}",
        f"*Bilan généré le {horodatage_creation}*",
        "",
        f"Période consolidée automatiquement (Intervals.icu) : du {date_debut} au {date_fin}.",
        "",
    ]

    if prochaines_courses:
        lignes_md.append("## 🎯 Prochaines échéances (Calendrier Intervals.icu)")
        for c in prochaines_courses:
            dist_c = f" ({c['distance_km']} km)" if c.get("distance_km") else ""
            sport_c = f" • {c['sport']}" if c.get("sport") else ""
            lignes_md.append(f"- **J-{c['jours']}** ({c['date']}) — **{c['categorie_label']}** : {c['nom']}{dist_c}{sport_c}")
        lignes_md.extend(["", "---", ""])

    for date_jour in dates_triees:
        donnees = journal[date_jour]
        if not donnees["sante"] and not donnees["activites"]:
            continue

        lignes_md.append(f"### 📅 Date : {date_jour}")

        if donnees["sante"]:
            lignes_md.append("**📊 Constantes de santé :**")
            for cle in sorted(donnees["sante"].keys()):
                lignes_md.append(f"- {cle} : {donnees['sante'][cle]}")
            lignes_md.append("")

        if donnees["activites"]:
            lignes_md.append("**🏃 Activités :**")
            for act in donnees["activites"]:
                if act.get("compact"):
                    charge_txt = f" | Charge: {act['charge']}" if act["charge"] else ""
                    lignes_md.append(
                        f"- **Vélotaf** ({act['titre']}) : {act['dist']} km | "
                        f"Temps: {act['temps']} | D+: {act['dplus']}m | FC Moy: {act['fc_moy']}{charge_txt}"
                    )
                else:
                    lignes_md.append(
                        f"- **{act['type']}** ({act['titre']}) : {act['dist']} km | "
                        f"Temps: {act['temps']} | D+: {act['dplus']}m | FC Moy: {act['fc']}"
                    )
                    if act.get("ressenti"):
                        lignes_md.append(f"  - *Ressenti athlète* : {act['ressenti']}")
                    if act["extras"]:
                        lignes_md.append(f"  - *Métriques* : {' | '.join(act['extras'])}")
                    if act["zones_fc"]:
                        lignes_md.append(f"  - *Zones FC* : {act['zones_fc']}")
                    if act["zones_p"]:
                        lignes_md.append(f"  - *Zones Puissance* : {act['zones_p']}")
                    if act["intervalles"]:
                        lignes_md.append(f"  - *Blocs de travail* : {' / '.join(act['intervalles'])}")
            lignes_md.append("")

        lignes_md.append("---")

    fatigue = (ressenti.get("fatigue") or "").strip()
    nutrition = (ressenti.get("nutrition") or "").strip()
    materiel = (ressenti.get("materiel") or "").strip()

    lignes_md.extend([
        "",
        "## ✍️ Contexte et Ressenti Global",
        f"- **Fatigue, douleurs ou sensations** : {fatigue if fatigue else 'Rien à signaler.'}",
        f"- **Nutrition et Hydratation** : {nutrition if nutrition else 'Rien à signaler.'}",
        f"- **Usure du matériel** : {materiel if materiel else 'Rien à signaler.'}",
        "",
    ])

    # --- Données structurées pour le mini tableau de bord ---
    courbe_charge = []
    courbe_recup = []
    vfc_vals = []
    sommeil_7j_secs = []
    dernier_ctl = dernier_atl = dernier_tsb = None
    derniere_vfc = None
    dernier_sommeil_txt = None
    dernier_sommeil_score = None

    date_limite_7j = (aujourd_hui - timedelta(days=6)).isoformat()
    sante_triee = sorted([j for j in donnees_sante if j.get("id")], key=lambda x: x["id"])
    for j in sante_triee:
        d_j = j["id"]
        if j.get("ctl") is not None and j.get("atl") is not None:
            ctl_v = round(float(j["ctl"]), 1)
            atl_v = round(float(j["atl"]), 1)
            tsb_v = round(ctl_v - atl_v, 1)
            courbe_charge.append({"Date": d_j, "Fitness (CTL)": ctl_v, "Fatigue (ATL)": atl_v, "Forme (TSB)": tsb_v})
            dernier_ctl, dernier_atl, dernier_tsb = ctl_v, atl_v, tsb_v

        vfc_v = round(float(j["hrv"]), 1) if j.get("hrv") is not None else None
        rhr_v = int(round(float(j["restingHR"]))) if j.get("restingHR") is not None else None
        if vfc_v is not None:
            vfc_vals.append(vfc_v)
            derniere_vfc = vfc_v
        if vfc_v is not None or rhr_v is not None:
            courbe_recup.append({"Date": d_j, "VFC (ms)": vfc_v, "FC Repos (bpm)": rhr_v})

        s_sec = j.get("sleepSecs") or (j["sleepHours"] * 3600 if j.get("sleepHours") else None)
        if s_sec:
            if d_j >= date_limite_7j:
                sommeil_7j_secs.append(float(s_sec))
            dernier_sommeil_txt = formater_sommeil(s_sec)
            dernier_sommeil_score = int(round(float(j["sleepScore"]))) if j.get("sleepScore") is not None else None

    vol_7j_km = 0.0
    vol_7j_dplus = 0
    vol_7j_nb = 0
    activites_a_noter = []
    acts_triees = sorted(
        [a for a in donnees_activites if len(a.get("start_date_local") or "") >= 10],
        key=lambda a: a.get("start_date_local", ""),
        reverse=True,
    )
    for act in acts_triees:
        duree_sec = act.get("moving_time") or act.get("elapsed_time") or 0
        if duree_sec < DUREE_MIN_ACTIVITE:
            continue
        d_a = act["start_date_local"][:10]
        if d_a >= date_limite_7j:
            vol_7j_km += (act.get("distance") or 0) / 1000.0
            vol_7j_dplus += int(round(act.get("total_elevation_gain") or 0))
            vol_7j_nb += 1
        if not est_velotaf(act) and act.get("id") and len(activites_a_noter) < 3:
            r_cur = normaliser_rpe(act.get("icu_rpe"))
            f_cur = normaliser_feeling(act.get("feel"))
            if r_cur is None or f_cur is None:
                activites_a_noter.append({
                    "id": act["id"],
                    "date": d_a,
                    "type": TRADUCTION_SPORTS.get(act.get("type", ""), act.get("type") or "Activité"),
                    "titre": act.get("name") or TRADUCTION_SPORTS.get(act.get("type", ""), "Activité"),
                    "dist_km": round((act.get("distance") or 0) / 1000.0, 1),
                    "rpe": r_cur,
                    "feel": f_cur,
                })

    moy_vfc = round(sum(vfc_vals) / len(vfc_vals), 1) if vfc_vals else None
    moy_sommeil_7j = formater_sommeil(sum(sommeil_7j_secs) / len(sommeil_7j_secs)) if sommeil_7j_secs else None

    dashboard = {
        "ctl": dernier_ctl,
        "atl": dernier_atl,
        "tsb": dernier_tsb,
        "vol_7j_km": round(vol_7j_km, 1),
        "vol_7j_dplus": vol_7j_dplus,
        "vol_7j_nb": vol_7j_nb,
        "vfc_derniere": derniere_vfc,
        "vfc_moy": moy_vfc,
        "sommeil_dernier": dernier_sommeil_txt,
        "sommeil_score": dernier_sommeil_score,
        "sommeil_moy_7j": moy_sommeil_7j,
        "courbe_charge": courbe_charge,
        "courbe_recup": courbe_recup,
        "prochaines_courses": prochaines_courses,
        "activites_a_noter": activites_a_noter,
    }

    if progress_cb:
        progress_cb(100, "Bilan prêt !")

    return {
        "contenu": "\n".join(lignes_md),
        "nom_fichier": f"bilan_sante_sport_{slugify(nom_affiche)}.txt",
        "nb_jours_sante": len(donnees_sante),
        "nb_activites": len(donnees_activites),
        "dashboard": dashboard,
    }


def envoyer_vers_drive(contenu_texte, web_app_url):
    url = (web_app_url or "").strip()
    if not url:
        return False, "Aucune URL Google Apps Script renseignée."

    donnees_binaires = contenu_texte.encode("utf-8")
    entetes = {
        "Content-Type": "text/plain; charset=utf-8",
        "User-Agent": "Mozilla/5.0",
    }
    derniere_erreur = ""
    for tentative in range(1, 3):
        try:
            req = urllib.request.Request(url, data=donnees_binaires, headers=entetes, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                if resp.getcode() == 200:
                    return True, "Document mis à jour sur Google Drive !"
                derniere_erreur = f"HTTP {resp.getcode()}"
        except Exception as e:
            derniere_erreur = str(e)
        if tentative < 2:
            time.sleep(2)
    return False, f"Échec Drive ({derniere_erreur}). Vous pouvez tout de même télécharger le fichier ci-dessous."


# =========================================================
# NETTOYAGE NOTEBOOKLM & ENVOI SÉANCE INTERVALS.ICU
# =========================================================
_RE_ETAPE_INTERVALS = re.compile(
    r"^\s*(?:[-*•]\s+)+(?=[0-9]|ramp\b|freeride\b|press\s+lap\b)",
    re.IGNORECASE,
)
_RE_TITRE_SECTION = re.compile(
    r"(?<!^)(?<!\n)\s+((?:Échauffement|Echauffement|Warm\s*up|Corps\s+de\s+séance|Corps\s+de\s+seance|"
    r"Blocs?\b[^-\n]{0,35}|Fractionné[^-\n]{0,30}|Fractionne[^-\n]{0,30}|Séries?[^-\n]{0,30}|Series?[^-\n]{0,30}|"
    r"Côtes?\b[^-\n]{0,30}|Cotes?\b[^-\n]{0,30}|Retour\s+au\s+calme|Cool\s*down|Récupération|Recuperation)(?:\s+\d+x)?)(?=\s+-\s)",
    re.IGNORECASE,
)


def _nettoyer_ligne_notebooklm(ligne):
    s = ligne.strip()
    if not s:
        return ""
    s = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]", "", s)
    s = re.sub(r"^[•*]\s+", "- ", s)
    if not s.startswith("- "):
        s = re.sub(r"^#{1,6}\s*", "", s)
        s = re.sub(r"^\*\*(.+?)\*\*:?$", r"\1", s)
        s = re.sub(r"^__(.+?)__:?$", r"\1", s)
    return s.strip()


def _reconstruire_ligne_unique(texte):
    s = re.sub(r"\s+", " ", texte).strip()
    s = _RE_TITRE_SECTION.sub(r"\n\n\1", s)
    s = re.sub(r"\s+-\s+(?=[0-9]|ramp\b|freeride\b|press\s+lap\b|Z[1-7]\b)", r"\n- ", s, flags=re.IGNORECASE)
    return s.strip()


def nettoyer_bloc_notebooklm(texte):
    brut = (texte or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not brut:
        return ""

    blocs_code = re.findall(r"```[^\n]*\n(.*?)```", brut, flags=re.DOTALL)
    if blocs_code:
        choisi = next(
            (b for b in blocs_code if any(_RE_ETAPE_INTERVALS.match(l) for l in b.splitlines())),
            blocs_code[0],
        )
        lignes = [_nettoyer_ligne_notebooklm(l) for l in choisi.strip().splitlines()]
        return "\n".join(lignes).strip()

    lignes_brutes = [l for l in brut.splitlines() if l.strip()]
    if len(lignes_brutes) == 1 and re.search(r"\s+-\s+(?:[0-9]|ramp\b|Z[1-7]\b)", lignes_brutes[0], flags=re.IGNORECASE):
        brut = _reconstruire_ligne_unique(lignes_brutes[0])

    lignes = [_nettoyer_ligne_notebooklm(l) for l in brut.splitlines()]
    indices_etapes = [i for i, l in enumerate(lignes) if _RE_ETAPE_INTERVALS.match(l) or l.startswith("- ")]
    if indices_etapes:
        debut = indices_etapes[0]
        if debut > 0 and lignes[debut - 1] and len(lignes[debut - 1]) <= 60 and not lignes[debut - 1].endswith("."):
            debut -= 1
        fin = indices_etapes[-1]
        extrait = lignes[debut : fin + 1]
        return re.sub(r"\n{3,}", "\n\n", "\n".join(extrait)).strip()

    return "\n".join(lignes).strip()


def envoyer_entrainement_intervals(athlete_id, api_key, date_iso, sport_type, nom_seance, description):
    athlete_id = (athlete_id or "0").strip() or "0"
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("La clé API Intervals.icu est obligatoire.")
    datetime.strptime(date_iso, "%Y-%m-%d")

    payload = {
        "category": "WORKOUT",
        "start_date_local": f"{date_iso}T00:00:00",
        "type": sport_type,
        "name": nom_seance.strip(),
        "description": description,
    }
    jeton = base64.b64encode(f"API_KEY:{api_key}".encode("utf-8")).decode("utf-8")
    url = f"{BASE_URL_API}/athlete/{athlete_id}/events"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Basic {jeton}",
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            brut = resp.read().decode("utf-8")
            return json.loads(brut) if brut else {}
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="ignore").strip()
        except Exception:
            pass
        raise RuntimeError(f"Erreur API Intervals.icu (HTTP {e.code}) : {detail or e.reason}")



# =========================================================
# PROFIL ATHLÈTE INITIAL POUR NOTEBOOKLM
# =========================================================
JOURS_SEMAINE = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
STATUTS_JOUR = [
    "Repos",
    "Séance [FIXE]",
    "Créneau [MODULABLE]",
    "Travail / Contrainte forte",
]
DISCIPLINES_LISTE = [
    "Trail",
    "Course à pied (route)",
    "Vélo de route",
    "VTT",
    "Gravel",
    "Home Trainer",
    "Renforcement musculaire / PPG",
    "Natation",
    "Randonnée / Marche",
]
PRIORITES_LISTE = [
    "Endurance fondamentale (Z2)",
    "Vitesse / VMA",
    "Seuil / Tempo",
    "Dénivelé positif (montée)",
    "Technique de descente",
    "Prévention des blessures / Renforcement",
    "Gestion du poids & nutrition",
    "Plaisir & régularité",
]


def recuperer_metriques_athlete_intervals(athlete_id, api_key):
    """Récupère les métriques de base (nom, sexe, âge, taille, poids, FC repos/max, LTHR, FTP, zones) depuis Intervals.icu."""
    athlete_id = (athlete_id or "0").strip() or "0"
    api_key = (api_key or "").strip()
    if not api_key:
        raise ValueError("Renseignez d'abord votre clé API Intervals.icu dans le bandeau supérieur.")

    data = requete_api(f"{BASE_URL_API}/athlete/{athlete_id}", api_key)
    if not isinstance(data, dict):
        return {}

    infos = {}
    if data.get("name"):
        infos["nom"] = str(data["name"]).strip()
    sex = (data.get("sex") or "").upper()
    if sex == "M":
        infos["sexe"] = "Homme"
    elif sex == "F":
        infos["sexe"] = "Femme"

    # Âge calculé depuis la date de naissance Intervals.icu (icu_date_of_birth)
    dob_raw = data.get("icu_date_of_birth") or data.get("date_of_birth") or data.get("dob")
    if dob_raw:
        try:
            dob_d = datetime.strptime(str(dob_raw)[:10], "%Y-%m-%d").date()
            auj = date.today()
            age_calc = auj.year - dob_d.year - ((auj.month, auj.day) < (dob_d.month, dob_d.day))
            if 10 <= age_calc <= 100:
                infos["age"] = age_calc
        except ValueError:
            pass

    # Taille (Intervals.icu stocke généralement height en mètres, ex: 1.78, ou parfois en cm)
    h_raw = data.get("height") if data.get("height") is not None else data.get("icu_height")
    if h_raw:
        try:
            h_val = float(h_raw)
            if 0.8 <= h_val <= 2.5:
                infos["taille"] = int(round(h_val * 100))
            elif 80 <= h_val <= 250:
                infos["taille"] = int(round(h_val))
        except (ValueError, TypeError):
            pass

    w_raw = data.get("icu_weight") if data.get("icu_weight") is not None else data.get("weight")
    if w_raw:
        try:
            w_val = float(w_raw)
            if 25 <= w_val <= 200:
                infos["poids"] = round(w_val, 1)
        except (ValueError, TypeError):
            pass

    rhr_raw = data.get("icu_resting_hr") if data.get("icu_resting_hr") is not None else data.get("resting_hr")
    if rhr_raw:
        try:
            infos["fc_repos"] = int(round(float(rhr_raw)))
        except (ValueError, TypeError):
            pass

    sport_settings = data.get("sportSettings") or []
    fc_max_trouve = None
    lthr_trouve = None
    ftp_trouve = None
    zones_fc_txt = ""

    for s in sport_settings:
        if not isinstance(s, dict):
            continue
        types_s = s.get("types") or []
        if s.get("max_hr") and (fc_max_trouve is None or "Run" in types_s):
            fc_max_trouve = int(round(float(s["max_hr"])))
        if s.get("lthr") and (lthr_trouve is None or "Run" in types_s):
            lthr_trouve = int(round(float(s["lthr"])))
        if s.get("ftp") and ("Ride" in types_s or "VirtualRide" in types_s or ftp_trouve is None):
            ftp_trouve = int(round(float(s["ftp"])))
        if s.get("hr_zones") and isinstance(s["hr_zones"], list) and ("Run" in types_s or not zones_fc_txt):
            bornes = [int(round(float(z))) for z in s["hr_zones"] if z]
            if len(bornes) >= 4:
                lignes_z = [f"Z1 : < {bornes[0]} bpm"]
                for i in range(len(bornes) - 1):
                    lignes_z.append(f"Z{i + 2} : {bornes[i]} - {bornes[i + 1]} bpm")
                lignes_z.append(f"Z{len(bornes) + 1} : > {bornes[-1]} bpm")
                zones_fc_txt = "\n".join(lignes_z[:5])

    if fc_max_trouve:
        infos["fc_max"] = fc_max_trouve
    if lthr_trouve:
        infos["lthr"] = lthr_trouve
    if ftp_trouve:
        infos["ftp"] = ftp_trouve
    if zones_fc_txt:
        infos["zones_fc"] = zones_fc_txt
    return infos

def calculer_zones_fc_auto(fc_max=0, fc_repos=0, lthr=0):
    """Calcule une estimation des 5 zones cardiaques si l'utilisateur ne les a pas saisies manuellement."""
    if lthr and lthr >= 100:
        z1 = int(round(lthr * 0.81))
        z2 = int(round(lthr * 0.89))
        z3 = int(round(lthr * 0.93))
        z4 = int(round(lthr * 0.99))
        return (
            f"*(Estimation automatique basée sur LTHR = {lthr} bpm)*\n"
            f"- **Z1 (Récupération)** : < {z1} bpm\n"
            f"- **Z2 (Endurance fondamentale)** : {z1} - {z2} bpm\n"
            f"- **Z3 (Tempo / Aérobie soutenu)** : {z2 + 1} - {z3} bpm\n"
            f"- **Z4 (Seuil anaérobie)** : {z3 + 1} - {z4} bpm\n"
            f"- **Z5 (VO2 Max / VMA)** : > {z4} bpm"
        )
    if fc_max and fc_max >= 120:
        if fc_repos and 30 <= fc_repos < fc_max - 40:
            hrr = fc_max - fc_repos
            b1 = int(round(fc_repos + hrr * 0.60))
            b2 = int(round(fc_repos + hrr * 0.70))
            b3 = int(round(fc_repos + hrr * 0.80))
            b4 = int(round(fc_repos + hrr * 0.90))
            methode = f"méthode Karvonen (FC Max {fc_max} / FC Repos {fc_repos})"
        else:
            b1 = int(round(fc_max * 0.60))
            b2 = int(round(fc_max * 0.70))
            b3 = int(round(fc_max * 0.80))
            b4 = int(round(fc_max * 0.90))
            methode = f"% FC Max ({fc_max} bpm)"
        return (
            f"*(Estimation automatique — {methode})*\n"
            f"- **Z1 (Récupération)** : < {b1} bpm\n"
            f"- **Z2 (Endurance fondamentale)** : {b1} - {b2} bpm\n"
            f"- **Z3 (Tempo)** : {b2 + 1} - {b3} bpm\n"
            f"- **Z4 (Seuil)** : {b3 + 1} - {b4} bpm\n"
            f"- **Z5 (VO2 Max / VMA)** : > {b4} bpm"
        )
    return "Non renseignées (à compléter dès que la FC Max ou la LTHR est connue)."



def generer_requetes_decouvrir_notebooklm(data):
    """Génère 3 à 5 requêtes sur mesure à copier-coller dans NotebookLM → Découvrir des sources."""
    disciplines = data.get("disciplines") or []
    priorites = data.get("priorites") or []
    niveau = (data.get("niveau") or "Intermédiaire").strip().lower()
    obj_nom = (data.get("obj_nom") or "").strip()
    obj_dist = data.get("obj_distance")
    obj_dplus = data.get("obj_dplus") or 0
    blessures = (data.get("blessures") or "").strip()
    nutri = (data.get("nutrition_habitudes") or "").strip()
    cycle_suivi = (data.get("cycle_suivi") or "Ne pas intégrer").strip()

    disc_principale = disciplines[0] if disciplines else "course à pied"
    requetes = []

    # 1. Entraînement spécifique discipline principale & objectif
    morceaux_ent = [f"Plan d'entraînement {disc_principale}"]
    if obj_nom:
        morceaux_ent.append(obj_nom)
    elif obj_dist:
        morceaux_ent.append(f"{int(round(obj_dist))} km")
    if obj_dplus and int(obj_dplus) >= 300:
        morceaux_ent.append(f"dénivelé {int(obj_dplus)}m D+")
    if niveau in ("débutant", "intermédiaire", "confirmé"):
        morceaux_ent.append(f"niveau {niveau}")

    mots_prio = []
    for p in priorites:
        pl = p.lower()
        if "endurance" in pl:
            mots_prio.append("entraînement polarisé 80/20 endurance fondamentale")
        elif "vma" in pl or "vitesse" in pl:
            mots_prio.append("développement VMA fractionné")
        elif "seuil" in pl:
            mots_prio.append("travail au seuil allure spécifique")
        elif "dénivelé" in pl:
            mots_prio.append("travail en côte montée")
        elif "descente" in pl:
            mots_prio.append("technique descente excentrique")
    if mots_prio:
        morceaux_ent.append(", ".join(mots_prio[:2]))
    else:
        morceaux_ent.append("entraînement polarisé 80/20 zones cardiaques et structuration de cycle")

    requetes.append({
        "titre": f"Entraînement spécifique ({disc_principale})",
        "requete": " — ".join(morceaux_ent),
    })

    # 2. Entraînement croisé / discipline secondaire (si plusieurs disciplines)
    autres_disc = [d for d in disciplines[1:] if "renforcement" not in d.lower()]
    if autres_disc:
        disc_sec = autres_disc[0]
        requetes.append({
            "titre": f"Entraînement croisé ({disc_principale} + {disc_sec})",
            "requete": f"Entraînement croisé {disc_principale} et {disc_sec} : comment combiner les séances, gérer la charge et optimiser la progression",
        })
    elif any("renforcement" in d.lower() for d in disciplines) or any("renforcement" in p.lower() for p in priorites):
        requetes.append({
            "titre": f"Préparation physique & technique ({disc_principale})",
            "requete": f"Programme de renforcement musculaire spécifique et économie gestuelle pour {disc_principale} (exercices clés et fréquence)",
        })

    # 3. Prévention des blessures & récupération
    blessure_valide = blessures and blessures.lower() not in ("ras", "rien", "rien à signaler", "rien à signaler.", "aucune", "néant")
    if blessure_valide:
        requetes.append({
            "titre": "Prévention blessures & zones fragiles",
            "requete": f"Prévention et gestion des blessures en {disc_principale} ({blessures}) : renforcement ciblé, progressivité et récupération",
        })
    else:
        requetes.append({
            "titre": "Prévention des blessures & récupération",
            "requete": f"Prévention des blessures courantes en {disc_principale}, renforcement musculaire préventif, sommeil et récupération sportive",
        })

    # 4. Nutrition & hydratation à l'effort
    mots_nutri = [f"Nutrition et hydratation à l'effort pour {disc_principale}"]
    if obj_dist and float(obj_dist) >= 15:
        mots_nutri.append(f"ravitaillement distance {int(round(float(obj_dist)))} km et recharge glucidique")
    else:
        mots_nutri.append("alimentation quotidienne du sportif, hydratation et récupération")
    if nutri and any(k in nutri.lower() for k in ("sensible", "digest", "estomac", "ventre", "crampe")):
        mots_nutri.append("prévention des troubles digestifs et gut training")
    requetes.append({
        "titre": "Nutrition & hydratation",
        "requete": " : ".join(mots_nutri),
    })

    # 5. Physiologie féminine / cycle menstruel (uniquement si activé)
    if cycle_suivi and cycle_suivi != "Ne pas intégrer":
        if "ménopause" in cycle_suivi.lower():
            q_cycle = f"Entraînement sportif en {disc_principale} pendant la périménopause et la ménopause : adaptation charge, renforcement musculaire et récupération"
        else:
            q_cycle = f"Adaptation de l'entraînement en {disc_principale} selon les phases du cycle menstruel : impact sur la FC de repos, la VFC, l'intensité et la récupération"
        requetes.append({
            "titre": "Physiologie féminine & cycle",
            "requete": q_cycle,
        })

    return requetes


def generer_document_profil_notebooklm(data):
    """Génère le document Markdown de référence à importer une seule fois dans NotebookLM."""
    nom = (data.get("nom") or "Athlète").strip() or "Athlète"
    horodatage = datetime.now().strftime("%d/%m/%Y à %H:%M")

    disciplines = data.get("disciplines") or []
    priorites = data.get("priorites") or []
    zones_fc_saisies = (data.get("zones_fc") or "").strip()
    if zones_fc_saisies:
        bloc_zones_fc = "\n".join(
            f"- {l.strip()}" if not l.strip().startswith("-") else l.strip()
            for l in zones_fc_saisies.splitlines()
            if l.strip()
        )
    else:
        bloc_zones_fc = calculer_zones_fc_auto(
            fc_max=data.get("fc_max") or 0,
            fc_repos=data.get("fc_repos") or 0,
            lthr=data.get("lthr") or 0,
        )

    lignes = [
        f"# Profil Athlète, Objectifs & Exigences — {nom}",
        f"*Document de référence généré le {horodatage} — Source permanente NotebookLM*",
        "",
        "## Rôle de ce document (Consigne pour l'IA)",
        "Ce document regroupe toutes les données structurelles de l'athlète qui n'apparaissent pas dans le bilan quotidien extrait automatiquement d'Intervals.icu (profil, métriques de référence, objectifs de courses, semaine type, contraintes médicales, matériel et exigences de coaching). Croise systématiquement ces informations avec le dernier bilan quotidien avant toute analyse ou proposition de séance.",
        "",
        "---",
        "",
        "## 1. Identité, Gabarit & Profil Sportif",
        f"- **Athlète** : {nom}",
        f"- **Âge / Sexe** : {str(data['age']) + ' ans' if data.get('age') else 'Non renseigné'} | {data.get('sexe') or 'Non renseigné'}",
        f"- **Taille / Poids de référence** : {str(data['taille']) + ' cm' if data.get('taille') else 'Non renseignée'} | {str(data['poids']) + ' kg' if data.get('poids') else 'Non renseigné'}"
        + (f" (poids cible : {data['poids_cible']} kg)" if data.get("poids_cible") else ""),
        f"- **Niveau & expérience** : {data.get('niveau') or 'Intermédiaire'} ({data.get('experience') or 'non précisé'})",
        f"- **Disciplines pratiquées** : {', '.join(disciplines) if disciplines else 'Non précisées'}",
        "",
        "---",
        "",
        "## 2. Métriques Physiologiques & Zones d'Entraînement",
        f"- **FC Max** : {str(data['fc_max']) + ' bpm' if data.get('fc_max') else 'Non renseignée'}",
        f"- **FC Repos de référence** : {str(data['fc_repos']) + ' bpm' if data.get('fc_repos') else 'Non renseignée'}",
        f"- **FC Seuil (LTHR)** : {str(data['lthr']) + ' bpm' if data.get('lthr') else 'Non renseignée'}",
        f"- **VMA** : {str(data['vma']) + ' km/h' if data.get('vma') else 'Non renseignée'}",
        f"- **Allure seuil (course à pied)** : {data.get('allure_seuil') or 'Non renseignée'}",
        f"- **FTP Vélo / Home Trainer** : {str(data['ftp']) + ' W' if data.get('ftp') else 'Non renseignée'}",
        "",
        "### Zones de Fréquence Cardiaque",
        bloc_zones_fc,
        "",
        f"### Références & Records récents\n{data.get('records') or 'Aucun record ou chrono de référence renseigné.'}",
        "",
        "---",
        "",
        "## 3. Objectifs & Calendrier de Courses",
        "### Objectif Principal (Course A)",
    ]

    if data.get("obj_nom"):
        lignes.extend([
            f"- **Épreuve** : {data['obj_nom']}",
            f"- **Date** : {data.get('obj_date') or 'Non précisée'}",
            f"- **Profil** : {data.get('obj_distance') or '--'} km | D+ : {data.get('obj_dplus') or 0} m",
            f"- **Ambition** : {data.get('obj_ambition') or 'Terminer dans de bonnes conditions'}",
        ])
    else:
        lignes.append("- Aucun objectif principal défini pour le moment (maintien en forme / progression générale).")

    lignes.extend([
        "",
        "### Objectifs Secondaires (Courses B/C ou défis)",
        data.get("obj_secondaires") or "Aucun objectif secondaire renseigné.",
        "",
        f"### Priorités de progression\n- {', '.join(priorites) if priorites else 'Équilibre général endurance / santé'}",
        "",
        "---",
        "",
        "## 4. Organisation Type de la Semaine & Contraintes",
        f"- **Volume hebdomadaire souhaité** : {data.get('volume_hebdo') or 'Non précisé'}",
        "",
        "| Jour | Type de créneau | Détail des activités / contraintes |",
        "| :--- | :--- | :--- |",
    ])

    semaine = data.get("semaine") or {}
    for jour in JOURS_SEMAINE:
        j_info = semaine.get(jour) or {}
        statut = j_info.get("statut") or "Repos"
        detail = (j_info.get("detail") or "—").replace("\n", " ").replace("|", "/")
        lignes.append(f"| **{jour}** | {statut} | {detail} |")

    lignes.extend([
        "",
        "### Règles personnelles d'entraînement",
        data.get("regles_entrainement") or "Respecter la progressivité, éviter d'enchaîner deux séances très intenses et préserver la basse intensité (Zone 2).",
        "",
        "---",
        "",
        "## 5. Santé, Blessures & Prévention",
        f"- **Antécédents / zones fragiles** : {data.get('blessures') or 'Rien à signaler.'}",
        f"- **Contraintes spécifiques (semelles, sommeil, récupération)** : {data.get('contraintes_sante') or 'Aucune contrainte particulière.'}",
    ])

    cycle_suivi = (data.get("cycle_suivi") or "Ne pas intégrer").strip()
    if cycle_suivi and cycle_suivi != "Ne pas intégrer":
        lignes.extend([
            "",
            "### Suivi du cycle menstruel & physiologie féminine",
            f"- **Statut / type de suivi** : {cycle_suivi}",
        ])
        if data.get("cycle_duree"):
            lignes.append(f"- **Durée moyenne du cycle** : {data['cycle_duree']} jours")
        if data.get("cycle_symptomes"):
            lignes.append(f"- **Symptômes & ressenti par phase** : {data['cycle_symptomes']}")
        if data.get("cycle_adaptation"):
            lignes.append("- **Adaptation des séances souhaitée** : Oui, ajuster l'intensité ou le volume selon la phase du cycle et le ressenti.")
        lignes.append(
            "- **Consigne d'analyse physiologique** : Tenir compte des variations hormonales normales "
            "(notamment une hausse physiologique de la FC de repos, une légère baisse de la VFC ou un sommeil plus léger "
            "en phase lutéale) afin de ne pas les confondre avec un début de surentraînement."
        )

    lignes.extend([
        "",
        "---",
        "",
        "## 6. Matériel & Nutrition à l'Effort",
        f"- **Montre GPS, capteurs & Home Trainer** : {data.get('materiel_tech') or 'Non renseigné.'}",
        f"- **Chaussures & vélos utilisés** : {data.get('materiel_sport') or 'Non renseigné.'}",
        f"- **Habitudes nutrition / hydratation & tolérances** : {data.get('nutrition_habitudes') or 'Non renseigné.'}",
        "",
        "---",
        "",
        "## 7. Exigences de Coaching (Consignes pour NotebookLM)",
        f"- **Style de réponses souhaité** : {data.get('style_coaching') or 'Clair, structuré et concret'}",
        "- **Format des séances proposées** : toujours 100 % en français, dans un bloc de code brut compatible Intervals.icu / Garmin Connect (1 seule cible par étape, sans citations dans le bloc).",
        "- **Arbitrage de charge** : toujours vérifier la forme, le sommeil, la VFC, la FC de repos et le RPE du dernier bilan avant de proposer une séance intense.",
    ])

    if data.get("exigences_libres"):
        lignes.append(f"- **Exigences complémentaires** : {data['exigences_libres']}")

    requetes_decouvrir = generer_requetes_decouvrir_notebooklm(data)
    lignes.extend([
        "",
        "---",
        "",
        "## 8. Requêtes recommandées pour « Découvrir des sources » (NotebookLM)",
        "*À copier-coller une par une dans NotebookLM → + Ajouter des sources → Découvrir (choisir 2 à 3 articles par thème) :*",
    ])
    for idx_r, item_r in enumerate(requetes_decouvrir, start=1):
        lignes.append(f"{idx_r}. **{item_r['titre']}** : `{item_r['requete']}`")

    lignes.append("")
    return {
        "contenu": "\n".join(lignes),
        "nom_fichier": f"Profil_Athlete_NotebookLM_{slugify(nom)}.txt",
        "requetes_decouvrir": requetes_decouvrir,
    }


# =========================================================
# INTERFACE STREAMLIT
# =========================================================
def verifier_acces():
    """Protège l'application par mot de passe si APP_PASSWORD est défini dans les Secrets Streamlit."""
    mot_de_passe_attendu = ""
    try:
        mot_de_passe_attendu = str(st.secrets.get("APP_PASSWORD", "") or "").strip()
    except Exception:
        mot_de_passe_attendu = ""

    if not mot_de_passe_attendu:
        return True

    if st.session_state.get("acces_autorise"):
        return True

    st.title("🏃 Bilan Sport & Santé")
    st.caption("Accès réservé — saisissez le code d'accès partagé.")
    with st.form("form_acces"):
        saisie = st.text_input("Code d'accès", type="password", placeholder="Mot de passe de l'application")
        valider = st.form_submit_button("🔓 Ouvrir l'application", type="primary", use_container_width=True)
        if valider:
            if hmac.compare_digest(saisie.strip(), mot_de_passe_attendu):
                st.session_state["acces_autorise"] = True
                st.rerun()
            else:
                st.error("❌ Code d'accès incorrect.")
    st.stop()


verifier_acces()

st.title("🏃 Bilan Sport & Santé")
st.caption("Version Web Cloud • 100 % Intervals.icu (aucune donnée conservée sur le serveur)")

if "dernier_bilan" not in st.session_state:
    st.session_state.dernier_bilan = None
if "dernier_profil_nlm" not in st.session_state:
    st.session_state.dernier_profil_nlm = None
if "workout_text" not in st.session_state:
    st.session_state.workout_text = (
        "Échauffement\n- 15m Z2 HR\n\n"
        "Blocs seuil 3x\n- 8m Z4 HR\n- 3m Z1 HR\n\n"
        "Retour au calme\n- 10m Z1 HR"
    )

# Bloc connexion (en session uniquement)
with st.expander("🔑 Connexion Intervals.icu", expanded=not bool(st.session_state.get("api_key"))):
    col1, col2 = st.columns([2, 1])
    with col1:
        nom_user = st.text_input("Prénom / Nom", value=st.session_state.get("nom_user", ""), placeholder="ex: Alain, Karine...", key="nom_user")
    with col2:
        athlete_id = st.text_input("Athlete ID", value=st.session_state.get("athlete_id", "0"), help="Laissez 0 (détection automatique) ou indiquez votre ID Intervals.icu (ex: i12345).", key="athlete_id")

    api_key = st.text_input(
        "Clé API Intervals.icu *",
        type="password",
        placeholder="Intervals.icu → Paramètres → Paramètres développeur → Clé API",
        key="api_key",
    )

    col3, col4 = st.columns(2)
    with col3:
        nb_jours = st.slider("Période (jours glissants)", min_value=7, max_value=90, value=30)
    with col4:
        inclure_intervalles = st.checkbox("Inclure les blocs de travail / intervalles", value=True)
        inclure_cycle = st.checkbox(
            "Inclure le suivi du cycle menstruel (si renseigné)",
            value=False,
            help="Ajoute la phase du cycle depuis Intervals.icu (/wellness) lorsqu'elle est activée sur votre compte.",
        )

    web_app_url = st.text_input(
        "URL Google Drive Apps Script (optionnel)",
        placeholder="Laisser vide pour télécharger / copier le bilan directement",
        key="web_app_url",
    )

    if st.button("🔍 Vérifier ma connexion Intervals.icu", use_container_width=True, disabled=not bool(api_key)):
        try:
            with st.spinner("Test de la clé API Intervals.icu..."):
                verif = verifier_connexion_intervals(athlete_id, api_key)
            plat_txt = ", ".join(verif["plateformes"]) if verif["plateformes"] else "non détectée automatiquement"
            auto_txt = (
                f" • Envoi séances auto actif : {', '.join(verif['envoi_auto'])}"
                if verif["envoi_auto"]
                else " • Pensez à cocher l'envoi des entraînements dans Intervals.icu → Connexions si vous voulez les recevoir sur votre montre."
            )
            st.success(f"✅ Connecté en tant que **{verif['nom']}** (ID `{verif['id']}`). Montre / passerelle : {plat_txt}.{auto_txt}")
        except Exception as e:
            st.error(f"❌ {e}")

tab_bilan, tab_seance, tab_profil_nlm, tab_aide = st.tabs(["📊 Bilan", "📤 Séance", "🧩 Profil NotebookLM", "ℹ️ Aide & Installation"])

# ---------------------------------------------------------
# ONGLET 1 : BILAN
# ---------------------------------------------------------
with tab_bilan:
    with st.expander("✍️ Ajouter un ressenti global (optionnel)"):
        fatigue = st.text_input("Fatigue, douleurs ou sensations", placeholder="ex: jambes lourdes, genoux RAS...")
        nutrition = st.text_input("Nutrition et hydratation", placeholder="ex: Isostar, maltodextrine, gommes...")
        materiel = st.text_input("Usure et matériel", placeholder="ex: chaussures trail, pneus VTT...")

    if st.button("▶ Générer le bilan", type="primary", use_container_width=True, disabled=not bool(api_key)):
        barre = st.progress(5, text="Connexion à Intervals.icu...")
        try:
            res = generer_bilan_intervals(
                nom=nom_user,
                athlete_id=athlete_id,
                api_key=api_key,
                nb_jours=nb_jours,
                inclure_intervalles=inclure_intervalles,
                inclure_cycle=inclure_cycle,
                ressenti={"fatigue": fatigue, "nutrition": nutrition, "materiel": materiel},
                progress_cb=lambda pct, msg: barre.progress(min(max(pct, 0), 100), text=msg),
            )
            st.session_state.dernier_bilan = res
            st.success(f"Bilan prêt : {res['nb_jours_sante']} jours de santé et {res['nb_activites']} activités analysés.")

            if web_app_url.strip():
                with st.spinner("Envoi automatique vers Google Drive..."):
                    ok_drv, msg_drv = envoyer_vers_drive(res["contenu"], web_app_url)
                if ok_drv:
                    st.success(f"☁️ {msg_drv}")
                else:
                    st.warning(f"⚠️ {msg_drv}")
        except Exception as e:
            barre.empty()
            st.error(str(e))

    if not api_key:
        st.info("Renseignez votre clé API Intervals.icu dans la section **🔑 Connexion Intervals.icu** ci-dessus pour commencer.")

    if st.session_state.dernier_bilan:
        bilan = st.session_state.dernier_bilan
        dash = bilan.get("dashboard") or {}

        # --- Mini Tableau de Bord ---
        st.markdown("### 📈 Tableau de bord rapide")
        courses_a = dash.get("prochaines_courses") or []
        if courses_a:
            c0 = courses_a[0]
            dist_c0 = f" ({c0['distance_km']} km)" if c0.get("distance_km") else ""
            st.info(f"🎯 **Prochaine échéance ({c0['categorie_label']}) :** J-{c0['jours']} avant **{c0['nom']}**{dist_c0} ({c0['date']})")

        k1, k2 = st.columns(2)
        with k1:
            tsb = dash.get("tsb")
            if tsb is not None:
                if tsb >= 5:
                    etat_tsb = "Frais / Affûté"
                elif tsb >= -10:
                    etat_tsb = "Zone optimale"
                elif tsb >= -25:
                    etat_tsb = "Charge soutenue"
                else:
                    etat_tsb = "Fatigue élevée"
                st.metric(
                    "Forme (TSB)",
                    f"{tsb:+}",
                    delta=f"{etat_tsb} • Fit {dash.get('ctl')} / Fat {dash.get('atl')}",
                    delta_color="off",
                )
            else:
                st.metric("Forme (TSB)", "--")

            vfc_d = dash.get("vfc_derniere")
            vfc_m = dash.get("vfc_moy")
            if vfc_d is not None:
                delta_vfc = f"{round(vfc_d - vfc_m, 1):+} ms vs moy. {vfc_m}" if vfc_m is not None else None
                st.metric("VFC nocturne", f"{vfc_d} ms", delta=delta_vfc)
            else:
                st.metric("VFC nocturne", "--")

        with k2:
            st.metric(
                "Volume 7 jours",
                f"{dash.get('vol_7j_km', 0)} km",
                delta=f"D+ {dash.get('vol_7j_dplus', 0)} m • {dash.get('vol_7j_nb', 0)} sortie(s)",
                delta_color="off",
            )
            som_d = dash.get("sommeil_dernier")
            if som_d:
                som_det = []
                if dash.get("sommeil_score") is not None:
                    som_det.append(f"Score {dash['sommeil_score']}/100")
                if dash.get("sommeil_moy_7j"):
                    som_det.append(f"Moy. 7j : {dash['sommeil_moy_7j']}")
                st.metric("Sommeil", som_d, delta=" • ".join(som_det) if som_det else None, delta_color="off")
            else:
                st.metric("Sommeil", "--")

        courbe_c = dash.get("courbe_charge") or []
        courbe_r = dash.get("courbe_recup") or []
        if courbe_c or courbe_r:
            try:
                import pandas as pd
                if courbe_c:
                    st.caption("Courbe de charge (Fitness / Fatigue / Forme)")
                    df_c = pd.DataFrame(courbe_c).set_index("Date")
                    st.line_chart(df_c, height=220)
                if courbe_r and any(x.get("VFC (ms)") is not None for x in courbe_r):
                    with st.expander("💓 Courbe VFC & FC Repos"):
                        df_r = pd.DataFrame(courbe_r).set_index("Date")
                        st.line_chart(df_r, height=200)
            except Exception:
                pass

        # --- Séances récentes sans RPE / Forme ---
        a_noter = dash.get("activites_a_noter") or []
        if a_noter and api_key:
            with st.expander(f"📝 Noter mes dernières séances sans ressenti ({len(a_noter)})"):
                st.caption("Complétez votre RPE (effort perçu 1–10) et votre forme (1–5) directement vers Intervals.icu.")
                for act_n in a_noter:
                    st.markdown(f"**{act_n['date']} — {act_n['type']} : {act_n['titre']}** ({act_n['dist_km']} km)")
                    cn1, cn2, cn3 = st.columns([2, 2, 1])
                    with cn1:
                        val_rpe = st.slider(
                            "RPE (1-10)", 1, 10,
                            value=int(act_n["rpe"]) if act_n.get("rpe") else 5,
                            key=f"rpe_act_{act_n['id']}",
                        )
                    with cn2:
                        val_feel = st.slider(
                            "Forme (1-5)", 1, 5,
                            value=int(act_n["feel"]) if act_n.get("feel") else 3,
                            key=f"feel_act_{act_n['id']}",
                        )
                    with cn3:
                        st.write("")
                        if st.button("💾", key=f"save_act_{act_n['id']}", help="Envoyer vers Intervals.icu", use_container_width=True):
                            try:
                                mettre_a_jour_ressenti_activite_intervals(act_n["id"], api_key, rpe=val_rpe, feel=val_feel)
                                st.success(f"✅ Enregistré pour « {act_n['titre']} » (RPE {val_rpe}/10, Forme {val_feel}/5).")
                            except Exception as e:
                                st.error(str(e))

        st.divider()
        st.download_button(
            label=f"⬇️ Télécharger {bilan['nom_fichier']}",
            data=bilan["contenu"].encode("utf-8"),
            file_name=bilan["nom_fichier"],
            mime="text/plain",
            use_container_width=True,
        )
        with st.expander("📄 Aperçu / Copier le texte du bilan (icône de copie en haut à droite)"):
            st.code(bilan["contenu"], language="markdown")

# ---------------------------------------------------------
# ONGLET 2 : ENVOI DE SÉANCE (SIMPLE + MULTI-SÉANCES)
# ---------------------------------------------------------
with tab_seance:
    st.caption(
        "Collez une séance ou un plan hebdomadaire généré par NotebookLM : l'envoi passe par Intervals.icu "
        "(et se synchronise automatiquement sur votre montre Garmin, Coros ou Suunto si l'option est activée)."
    )

    mode_envoi = st.radio(
        "Mode d'envoi",
        ["Une séance", "Plan de la semaine (multi-séances)"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if mode_envoi == "Une séance":
        c_date, c_sport = st.columns(2)
        with c_date:
            date_seance = st.date_input("Date de la séance", value=date.today() + timedelta(days=1))
        with c_sport:
            sport_label = st.selectbox("Discipline", list(SPORTS_ENVOI_INTERVALS.keys()))

        nom_seance = st.text_input("Nom de la séance *", placeholder="ex: Trail Seuil 3x8m Z4, Home Trainer Sweet Spot...")

        col_lbl, col_clean = st.columns([2, 1])
        with col_lbl:
            st.markdown("**Contenu de la séance (NotebookLM / Intervals.icu) \\***")
        with col_clean:
            if st.button("✨ Nettoyer le collage", use_container_width=True):
                st.session_state.workout_text = nettoyer_bloc_notebooklm(st.session_state.workout_text)
                st.rerun()

        st.text_area(
            "Contenu de la séance",
            key="workout_text",
            height=200,
            label_visibility="collapsed",
        )

        # Vérification & aperçu automatique avant envoi
        analyse = analyser_seance_intervals(st.session_state.workout_text)
        if analyse["valide"]:
            infos_a = [f"{analyse['nb_blocs']} bloc(s)", f"{analyse['nb_etapes']} étape(s)"]
            if analyse["duree_totale_sec"] > 0:
                infos_a.insert(0, f"⏱️ Durée estimée : ~{formater_duree_courte(analyse['duree_totale_sec'])}")
            if analyse["distance_totale_m"] > 0:
                infos_a.append(f"📏 Distance : {analyse['distance_totale_m'] / 1000:.2f} km".replace(".", ","))
            if analyse["a_etapes_libres"]:
                infos_a.append("inclut étape(s) libre(s) Lap")
            st.caption(" • ".join(infos_a))
        for av in analyse["avertissements"]:
            st.warning(f"⚠️ {av}")

        if st.button("📤 Envoyer vers Intervals.icu", type="primary", use_container_width=True, disabled=not bool(api_key)):
            if not nom_seance.strip():
                st.warning("Veuillez saisir un nom pour la séance.")
            else:
                desc_propre = nettoyer_bloc_notebooklm(st.session_state.workout_text)
                if not desc_propre:
                    st.warning("Veuillez coller le contenu de la séance.")
                else:
                    try:
                        with st.spinner("Envoi vers Intervals.icu..."):
                            envoyer_entrainement_intervals(
                                athlete_id=athlete_id,
                                api_key=api_key,
                                date_iso=date_seance.isoformat(),
                                sport_type=SPORTS_ENVOI_INTERVALS[sport_label],
                                nom_seance=nom_seance,
                                description=desc_propre,
                            )
                        st.success(
                            f"✅ Séance « {nom_seance.strip()} » ({sport_label}) planifiée le {date_seance.isoformat()} "
                            "dans Intervals.icu !"
                        )
                    except Exception as e:
                        st.error(str(e))
    else:
        st.caption(
            "Collez tout un plan de semaine proposé par NotebookLM (avec les jours ou dates en titre : "
            "*Mardi — Seuil*, *Jeudi — Z2*, *Samedi — Sortie longue*…). Chaque séance sera détectée automatiquement."
        )
        date_ref_sem = st.date_input("Date de début de référence", value=date.today(), key="multi_date_ref")
        texte_plan = st.text_area(
            "Collez votre plan de semaine NotebookLM ici",
            height=220,
            placeholder=(
                "Mardi — Trail Seuil 3x8m\nÉchauffement\n- 15m Z2 HR\n\nBlocs seuil 3x\n- 8m Z4 HR\n- 3m Z1 HR\n\n"
                "Jeudi — Endurance fondamentale\n- 50m Z2 HR"
            ),
            key="multi_plan_text",
        )
        if st.button("🔎 Analyser le plan de la semaine", use_container_width=True):
            st.session_state["multi_seances"] = parser_plan_semaine(texte_plan, date_reference=date_ref_sem)
            if not st.session_state["multi_seances"]:
                st.warning("Aucune séance détectée. Vérifiez que chaque séance commence par un jour (ex. Mardi — ...) ou une date, suivi d'étapes commençant par « - ».")

        seances_detectees = st.session_state.get("multi_seances") or []
        if seances_detectees:
            st.success(f"✅ {len(seances_detectees)} séance(s) détectée(s). Vérifiez les dates et disciplines avant d'envoyer :")
            sports_keys = list(SPORTS_ENVOI_INTERVALS.keys())
            seances_a_envoyer = []
            for idx_s, s_item in enumerate(seances_detectees):
                with st.container():
                    cs0, cs1, cs2, cs3 = st.columns([0.5, 1.4, 1.4, 2.2])
                    with cs0:
                        cocher = st.checkbox("OK", value=True, key=f"ms_ok_{idx_s}", label_visibility="collapsed")
                    with cs1:
                        d_s = st.date_input("Date", value=s_item["date"], key=f"ms_d_{idx_s}", label_visibility="collapsed")
                    with cs2:
                        idx_sp = sports_keys.index(s_item["sport"]) if s_item["sport"] in sports_keys else 0
                        sp_s = st.selectbox("Sport", sports_keys, index=idx_sp, key=f"ms_sp_{idx_s}", label_visibility="collapsed")
                    with cs3:
                        nom_s = st.text_input("Nom", value=s_item["nom"], key=f"ms_n_{idx_s}", label_visibility="collapsed")
                    with st.expander(f"Aperçu bloc #{idx_s + 1} ({s_item['nom']})"):
                        st.code(s_item["description"], language="text")
                    if cocher and nom_s.strip():
                        seances_a_envoyer.append({
                            "date": d_s.isoformat(),
                            "sport_label": sp_s,
                            "sport_type": SPORTS_ENVOI_INTERVALS[sp_s],
                            "nom": nom_s.strip(),
                            "description": s_item["description"],
                        })

            if st.button(
                f"📤 Tout envoyer vers Intervals.icu ({len(seances_a_envoyer)} séance(s))",
                type="primary",
                use_container_width=True,
                disabled=(not bool(api_key) or len(seances_a_envoyer) == 0),
            ):
                envoyees = 0
                erreurs_ms = []
                with st.spinner("Envoi du plan hebdomadaire vers Intervals.icu..."):
                    for s_env in seances_a_envoyer:
                        try:
                            envoyer_entrainement_intervals(
                                athlete_id=athlete_id,
                                api_key=api_key,
                                date_iso=s_env["date"],
                                sport_type=s_env["sport_type"],
                                nom_seance=s_env["nom"],
                                description=s_env["description"],
                            )
                            envoyees += 1
                        except Exception as e:
                            erreurs_ms.append(f"{s_env['nom']} ({s_env['date']}) : {e}")
                if envoyees:
                    st.success(f"✅ {envoyees}/{len(seances_a_envoyer)} séance(s) planifiée(s) dans Intervals.icu !")
                for err_m in erreurs_ms:
                    st.error(f"❌ {err_m}")

# ---------------------------------------------------------
# ONGLET 3 : PROFIL INITIAL NOTEBOOKLM
# ---------------------------------------------------------
with tab_profil_nlm:
    st.caption(
        "Remplissez ce formulaire une seule fois lors de la création de votre carnet NotebookLM. "
        "Il génère une fiche complète (objectifs, zones, semaine type, santé, matériel, exigences) "
        "à importer comme source permanente en complément de votre bilan quotidien."
    )

    # Initialisation propre de tous les champs du formulaire (pour import Intervals.icu + rechargement JSON)
    _nlm_defaults = {
        "nlm_nom": nom_user or "",
        "nlm_sexe": "Non précisé",
        "nlm_age": None,
        "nlm_taille": None,
        "nlm_poids": None,
        "nlm_poids_cible": "",
        "nlm_niveau": "Intermédiaire",
        "nlm_experience": "",
        "nlm_disciplines": ["Trail", "Course à pied (route)"],
        "nlm_fc_max": None,
        "nlm_fc_repos": None,
        "nlm_lthr": None,
        "nlm_vma": None,
        "nlm_allure_seuil": "",
        "nlm_ftp": None,
        "nlm_zones_fc": "",
        "nlm_records": "",
        "nlm_obj_nom": "",
        "nlm_obj_date": date.today() + timedelta(days=90),
        "nlm_obj_dist": 0.0,
        "nlm_obj_dplus": 0,
        "nlm_obj_ambition": "",
        "nlm_obj_sec": "",
        "nlm_priorites": ["Endurance fondamentale (Z2)", "Prévention des blessures / Renforcement"],
        "nlm_volume": "",
        "nlm_regles": "",
        "nlm_blessures": "",
        "nlm_contraintes_sante": "",
        "nlm_mat_tech": "",
        "nlm_mat_sport": "",
        "nlm_nutri": "",
        "nlm_cycle_suivi": "Ne pas intégrer",
        "nlm_cycle_duree": None,
        "nlm_cycle_symptomes": "",
        "nlm_cycle_adaptation": True,
        "nlm_style": "Direct, pragmatique et synthétique",
        "nlm_exigences": "",
    }
    for _j in JOURS_SEMAINE:
        _nlm_defaults[f"nlm_st_{_j}"] = "Repos"
        _nlm_defaults[f"nlm_det_{_j}"] = ""
    for _k, _v in _nlm_defaults.items():
        if _k not in st.session_state:
            st.session_state[_k] = _v

    # Rechargement d'un brouillon JSON sauvegardé précédemment
    with st.expander("📂 Recharger un brouillon Profil sauvegardé (.json)"):
        fichier_json = st.file_uploader("Choisir votre fichier brouillon (.json)", type=["json"], key="nlm_json_uploader")
        if fichier_json is not None and st.button("📥 Charger ce brouillon dans le formulaire", use_container_width=True):
            try:
                brouillon = json.loads(fichier_json.read().decode("utf-8"))
                if not isinstance(brouillon, dict):
                    raise ValueError("Format JSON invalide.")
                map_simple = {
                    "nom": "nlm_nom", "sexe": "nlm_sexe", "age": "nlm_age",
                    "taille": "nlm_taille", "poids": "nlm_poids", "poids_cible": "nlm_poids_cible",
                    "niveau": "nlm_niveau", "experience": "nlm_experience",
                    "fc_max": "nlm_fc_max", "fc_repos": "nlm_fc_repos", "lthr": "nlm_lthr",
                    "vma": "nlm_vma", "allure_seuil": "nlm_allure_seuil", "ftp": "nlm_ftp",
                    "zones_fc": "nlm_zones_fc", "records": "nlm_records",
                    "obj_nom": "nlm_obj_nom", "obj_ambition": "nlm_obj_ambition",
                    "obj_secondaires": "nlm_obj_sec", "volume_hebdo": "nlm_volume",
                    "regles_entrainement": "nlm_regles", "blessures": "nlm_blessures",
                    "contraintes_sante": "nlm_contraintes_sante", "materiel_tech": "nlm_mat_tech",
                    "materiel_sport": "nlm_mat_sport", "nutrition_habitudes": "nlm_nutri",
                    "cycle_suivi": "nlm_cycle_suivi", "cycle_duree": "nlm_cycle_duree",
                    "cycle_symptomes": "nlm_cycle_symptomes", "cycle_adaptation": "nlm_cycle_adaptation",
                    "style_coaching": "nlm_style", "exigences_libres": "nlm_exigences",
                }
                for cle_b, cle_s in map_simple.items():
                    if cle_b in brouillon:
                        st.session_state[cle_s] = brouillon[cle_b]
                if isinstance(brouillon.get("disciplines"), list):
                    st.session_state["nlm_disciplines"] = [d for d in brouillon["disciplines"] if d in DISCIPLINES_LISTE]
                if isinstance(brouillon.get("priorites"), list):
                    st.session_state["nlm_priorites"] = [p for p in brouillon["priorites"] if p in PRIORITES_LISTE]
                if brouillon.get("obj_date"):
                    try:
                        st.session_state["nlm_obj_date"] = datetime.strptime(str(brouillon["obj_date"])[:10], "%Y-%m-%d").date()
                    except ValueError:
                        pass
                if brouillon.get("obj_distance") is not None:
                    st.session_state["nlm_obj_dist"] = float(brouillon["obj_distance"] or 0.0)
                if brouillon.get("obj_dplus") is not None:
                    st.session_state["nlm_obj_dplus"] = int(brouillon["obj_dplus"] or 0)
                sem_b = brouillon.get("semaine") or {}
                for _j in JOURS_SEMAINE:
                    if isinstance(sem_b.get(_j), dict):
                        if sem_b[_j].get("statut") in STATUTS_JOUR:
                            st.session_state[f"nlm_st_{_j}"] = sem_b[_j]["statut"]
                        st.session_state[f"nlm_det_{_j}"] = sem_b[_j].get("detail") or ""
                st.session_state["nlm_import_msg"] = ("success", "✅ Brouillon chargé ! Modifiez uniquement ce qui a changé puis régénérez votre fiche.")
                st.rerun()
            except Exception as e:
                st.error(f"Impossible de lire ce brouillon JSON : {e}")

    if st.session_state.get("nlm_import_msg"):
        _msg_type, _msg_txt = st.session_state.pop("nlm_import_msg")
        if _msg_type == "success":
            st.success(_msg_txt)
        else:
            st.warning(_msg_txt)

    if api_key:
        if st.button("🔄 Pré-remplir mes métriques depuis Intervals.icu", use_container_width=True):
            try:
                with st.spinner("Lecture du profil Intervals.icu..."):
                    infos_icu = recuperer_metriques_athlete_intervals(athlete_id, api_key)

                correspondances = [
                    ("nom", "nlm_nom", "Nom"),
                    ("sexe", "nlm_sexe", "Sexe"),
                    ("age", "nlm_age", "Âge"),
                    ("taille", "nlm_taille", "Taille"),
                    ("poids", "nlm_poids", "Poids"),
                    ("fc_repos", "nlm_fc_repos", "FC Repos"),
                    ("fc_max", "nlm_fc_max", "FC Max"),
                    ("lthr", "nlm_lthr", "LTHR"),
                    ("ftp", "nlm_ftp", "FTP"),
                    ("zones_fc", "nlm_zones_fc", "Zones FC"),
                ]
                importes = []
                manquants = []
                for cle_src, cle_ui, libelle in correspondances:
                    if cle_src in infos_icu and infos_icu[cle_src] not in (None, ""):
                        st.session_state[cle_ui] = infos_icu[cle_src]
                        importes.append(libelle)
                    elif cle_src in ("age", "taille", "poids", "fc_max", "fc_repos"):
                        manquants.append(libelle)

                if importes:
                    msg = f"✅ Importés depuis Intervals.icu : {', '.join(importes)}."
                    if manquants:
                        msg += f" Non renseignés dans Intervals.icu (à compléter si besoin) : {', '.join(manquants)}."
                    st.session_state["nlm_import_msg"] = ("success", msg)
                else:
                    st.session_state["nlm_import_msg"] = (
                        "warning",
                        "Aucune métrique personnelle trouvée sur votre profil Intervals.icu. Complétez les champs manuellement.",
                    )
                st.rerun()
            except Exception as e:
                st.warning(f"Impossible de pré-remplir automatiquement : {e}")

    with st.form("form_profil_notebooklm"):
        st.subheader("1. Identité & Profil sportif")
        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            nlm_nom = st.text_input(
                "Prénom / Nom *",
                placeholder="ex: Sophie, Marc...",
                key="nlm_nom",
            )
        with c2:
            nlm_age = st.number_input(
                "Âge (ans)",
                min_value=14,
                max_value=95,
                step=1,
                placeholder="ex: 45",
                key="nlm_age",
            )
        with c3:
            sexes_opts = ["Non précisé", "Homme", "Femme"]
            nlm_sexe = st.selectbox("Sexe", sexes_opts, key="nlm_sexe")

        c4, c5, c6 = st.columns(3)
        with c4:
            nlm_taille = st.number_input(
                "Taille (cm)",
                min_value=120,
                max_value=220,
                step=1,
                placeholder="ex: 178",
                key="nlm_taille",
            )
        with c5:
            nlm_poids = st.number_input(
                "Poids actuel (kg)",
                min_value=35.0,
                max_value=160.0,
                step=0.5,
                placeholder="ex: 72.0",
                key="nlm_poids",
            )
        with c6:
            nlm_poids_cible = st.text_input("Poids cible (optionnel)", placeholder="ex: 68", key="nlm_poids_cible")

        c7, c8 = st.columns(2)
        with c7:
            nlm_niveau = st.selectbox("Niveau général", ["Débutant", "Intermédiaire", "Confirmé", "Expert"], key="nlm_niveau")
        with c8:
            nlm_experience = st.text_input("Ancienneté / pratique", placeholder="ex: 5 ans de trail, club 2x/sem", key="nlm_experience")

        nlm_disciplines = st.multiselect(
            "Disciplines pratiquées",
            DISCIPLINES_LISTE,
            key="nlm_disciplines",
        )

        st.subheader("2. Métriques physiologiques & Zones")
        m1, m2, m3 = st.columns(3)
        with m1:
            nlm_fc_max = st.number_input(
                "FC Max (bpm)",
                min_value=100,
                max_value=230,
                step=1,
                placeholder="Inconnue",
                key="nlm_fc_max",
            )
        with m2:
            nlm_fc_repos = st.number_input(
                "FC Repos (bpm)",
                min_value=30,
                max_value=110,
                step=1,
                placeholder="Inconnue",
                key="nlm_fc_repos",
            )
        with m3:
            nlm_lthr = st.number_input(
                "FC Seuil / LTHR (bpm)",
                min_value=100,
                max_value=215,
                step=1,
                placeholder="Inconnue",
                key="nlm_lthr",
            )

        m4, m5, m6 = st.columns(3)
        with m4:
            nlm_vma = st.number_input("VMA (km/h)", min_value=6.0, max_value=26.0, step=0.5, placeholder="Inconnue", key="nlm_vma")
        with m5:
            nlm_allure_seuil = st.text_input("Allure seuil CAP", placeholder="ex: 4:45/km", key="nlm_allure_seuil")
        with m6:
            nlm_ftp = st.number_input(
                "FTP Vélo (Watts)",
                min_value=50,
                max_value=500,
                step=5,
                placeholder="N/A",
                key="nlm_ftp",
            )

        nlm_zones_fc = st.text_area(
            "Zones FC (laisser vide = calcul automatique depuis LTHR ou FC Max)",
            height=90,
            placeholder="ex:\nZ1 : < 125 bpm\nZ2 : 125 - 142 bpm\nZ3 : 143 - 155 bpm\nZ4 : 156 - 168 bpm\nZ5 : > 168 bpm",
            key="nlm_zones_fc",
        )
        nlm_records = st.text_input("Chronos / références récentes", placeholder="ex: 10 km en 48 min, Trail 25 km 800 D+ en 2h50", key="nlm_records")

        st.subheader("3. Objectifs & Calendrier")
        o1, o2 = st.columns([2, 1])
        with o1:
            nlm_obj_nom = st.text_input("Objectif principal (Course A)", placeholder="ex: Trail 30 km, Semi-marathon d'Angers...", key="nlm_obj_nom")
        with o2:
            nlm_obj_date = st.date_input("Date de l'objectif", key="nlm_obj_date")

        o3, o4, o5 = st.columns([1, 1, 2])
        with o3:
            nlm_obj_dist = st.number_input("Distance (km)", min_value=0.0, max_value=300.0, step=1.0, key="nlm_obj_dist")
        with o4:
            nlm_obj_dplus = st.number_input("Dénivelé D+ (m)", min_value=0, max_value=15000, step=50, key="nlm_obj_dplus")
        with o5:
            nlm_obj_ambition = st.text_input("Objectif chrono / ambition", placeholder="ex: Finisher avec plaisir, viser < 3h30", key="nlm_obj_ambition")

        nlm_obj_sec = st.text_area(
            "Objectifs secondaires (Courses B/C, défis)",
            height=70,
            placeholder="ex: 10 km en mai, sortie trail 20 km en juin...",
            key="nlm_obj_sec",
        )
        nlm_priorites = st.multiselect(
            "Priorités de progression",
            PRIORITES_LISTE,
            key="nlm_priorites",
        )

        st.subheader("4. Semaine type & Contraintes")
        nlm_volume = st.text_input("Volume hebdomadaire souhaité", placeholder="ex: 3 à 4 séances / 5 à 7 h par semaine", key="nlm_volume")

        semaine_data = {}
        for jour in JOURS_SEMAINE:
            cj1, cj2 = st.columns([1, 2])
            with cj1:
                st_j = st.selectbox(jour, STATUTS_JOUR, key=f"nlm_st_{jour}")
            with cj2:
                det_j = st.text_input(
                    f"Détail {jour}",
                    placeholder="ex: 18h30 CAP club, Vélotaf, Renfo 20 min, Repos...",
                    key=f"nlm_det_{jour}",
                    label_visibility="collapsed",
                )
            semaine_data[jour] = {"statut": st_j, "detail": det_j}

        nlm_regles = st.text_area(
            "Règles personnelles d'entraînement",
            height=75,
            placeholder="ex: Pas de course à pied 2 jours de suite, entraînement polarisé 80/20, garder 1 jour de repos complet...",
            key="nlm_regles",
        )

        st.subheader("5. Santé, Matériel & Nutrition")
        nlm_blessures = st.text_input("Antécédents de blessures / zones fragiles", placeholder="ex: genou droit sensible, tendinite Achille en 2024, RAS...", key="nlm_blessures")
        nlm_contraintes_sante = st.text_input("Particularités (semelles, sommeil, contraintes pro)", placeholder="ex: semelles orthopédiques, travail posté...", key="nlm_contraintes_sante")
        nlm_mat_tech = st.text_input("Montre GPS, capteurs & Home Trainer", placeholder="ex: Garmin Forerunner 265, ceinture cardio, Tacx...", key="nlm_mat_tech")
        nlm_mat_sport = st.text_input("Chaussures & vélos utilisés", placeholder="ex: Chaussures trail + route, VTT, vélo route...", key="nlm_mat_sport")
        nlm_nutri = st.text_input("Habitudes nutrition / hydratation à l'effort", placeholder="ex: boisson isotonique, gommes/gels, estomac sensible...", key="nlm_nutri")

        with st.expander("🌸 Suivi du cycle menstruel (optionnel — athlètes féminines)", expanded=(st.session_state.get("nlm_sexe") == "Femme")):
            cy1, cy2 = st.columns([2, 1])
            with cy1:
                nlm_cycle_suivi = st.selectbox("Prise en compte par le coach IA", OPTIONS_SUIVI_CYCLE, key="nlm_cycle_suivi")
            with cy2:
                nlm_cycle_duree = st.number_input("Durée moy. (jours)", min_value=20, max_value=45, step=1, placeholder="ex: 28", key="nlm_cycle_duree")
            nlm_cycle_symptomes = st.text_area(
                "Symptômes & ressenti habituel selon les phases",
                height=70,
                placeholder="ex: fatigue / crampes J1-J2, meilleure tolérance à l'intensité en phase folliculaire, sommeil plus léger en fin de phase lutéale...",
                key="nlm_cycle_symptomes",
            )
            nlm_cycle_adaptation = st.checkbox("Adapter l'intensité des séances proposées selon la phase du cycle", key="nlm_cycle_adaptation")

        st.subheader("6. Exigences de coaching (IA NotebookLM)")
        nlm_style = st.selectbox(
            "Ton & niveau de détail souhaité",
            [
                "Direct, pragmatique et synthétique",
                "Pédagogique et détaillé (expliquer le pourquoi)",
                "Exigeant et orienté performance",
                "Bienveillant, progressif et axé plaisir / santé",
            ],
            key="nlm_style",
        )
        nlm_exigences = st.text_area(
            "Autres consignes pour votre coach IA",
            height=70,
            placeholder="ex: Toujours proposer un plan B plus court si fatigue, rappeler les étirements, adapter en cas de chaleur...",
            key="nlm_exigences",
        )

        generer_fiche = st.form_submit_button("🧩 Générer ma fiche Profil NotebookLM", type="primary", use_container_width=True)

    if generer_fiche:
        donnees_profil = {
            "nom": nlm_nom,
            "age": nlm_age,
            "sexe": nlm_sexe,
            "taille": nlm_taille,
            "poids": nlm_poids,
            "poids_cible": nlm_poids_cible.strip(),
            "niveau": nlm_niveau,
            "experience": nlm_experience.strip(),
            "disciplines": nlm_disciplines,
            "fc_max": nlm_fc_max or None,
            "fc_repos": nlm_fc_repos or None,
            "lthr": nlm_lthr or None,
            "vma": nlm_vma or None,
            "allure_seuil": nlm_allure_seuil.strip(),
            "ftp": nlm_ftp or None,
            "zones_fc": nlm_zones_fc,
            "records": nlm_records.strip(),
            "obj_nom": nlm_obj_nom.strip(),
            "obj_date": nlm_obj_date.isoformat() if nlm_obj_nom.strip() else "",
            "obj_distance": nlm_obj_dist or None,
            "obj_dplus": nlm_obj_dplus or 0,
            "obj_ambition": nlm_obj_ambition.strip(),
            "obj_secondaires": nlm_obj_sec.strip(),
            "priorites": nlm_priorites,
            "volume_hebdo": nlm_volume.strip(),
            "semaine": semaine_data,
            "regles_entrainement": nlm_regles.strip(),
            "blessures": nlm_blessures.strip(),
            "contraintes_sante": nlm_contraintes_sante.strip(),
            "materiel_tech": nlm_mat_tech.strip(),
            "materiel_sport": nlm_mat_sport.strip(),
            "nutrition_habitudes": nlm_nutri.strip(),
            "cycle_suivi": nlm_cycle_suivi,
            "cycle_duree": nlm_cycle_duree,
            "cycle_symptomes": nlm_cycle_symptomes.strip(),
            "cycle_adaptation": nlm_cycle_adaptation,
            "style_coaching": nlm_style,
            "exigences_libres": nlm_exigences.strip(),
        }
        fiche = generer_document_profil_notebooklm(donnees_profil)
        fiche["brouillon_json"] = json.dumps(donnees_profil, indent=2, ensure_ascii=False)
        fiche["nom_brouillon"] = f"brouillon_profil_{slugify(nlm_nom)}.json"
        st.session_state.dernier_profil_nlm = fiche
        st.success("✅ Votre fiche Profil NotebookLM est prête ! Téléchargez-la ou copiez-la pour l'ajouter comme source dans votre carnet.")

    if st.session_state.dernier_profil_nlm:
        fiche = st.session_state.dernier_profil_nlm
        cdl1, cdl2 = st.columns([2, 1])
        with cdl1:
            st.download_button(
                label=f"⬇️ Télécharger {fiche['nom_fichier']}",
                data=fiche["contenu"].encode("utf-8"),
                file_name=fiche["nom_fichier"],
                mime="text/plain",
                use_container_width=True,
            )
        with cdl2:
            if fiche.get("brouillon_json"):
                st.download_button(
                    label="💾 Brouillon (.json)",
                    data=fiche["brouillon_json"].encode("utf-8"),
                    file_name=fiche.get("nom_brouillon", "brouillon_profil.json"),
                    mime="application/json",
                    use_container_width=True,
                    help="Gardez ce fichier pour recharger votre formulaire plus tard sans tout ressaisir.",
                )
        with st.expander("📄 Aperçu / Copier la fiche (icône de copie en haut à droite)"):
            st.code(fiche["contenu"], language="markdown")

        requetes_dec = fiche.get("requetes_decouvrir") or []
        if requetes_dec:
            st.markdown("### 🔍 Requêtes sur mesure pour NotebookLM → Découvrir des sources")
            st.caption(
                "Dans un carnet NotebookLM vierge, importez d'abord votre fiche profil, votre bilan et le guide de syntaxe, "
                "puis cliquez sur **+ Ajouter des sources → Découvrir** et collez chaque requête ci-dessous "
                "(sélectionnez 2 à 3 articles pertinents par thème) :"
            )
            for idx_r, item_r in enumerate(requetes_dec, start=1):
                st.markdown(f"**{idx_r}. {item_r['titre']}**")
                st.code(item_r["requete"], language="text")

# ---------------------------------------------------------
# ONGLET 4 : AIDE & PROCÉDURE D'INSTALLATION
# ---------------------------------------------------------
with tab_aide:
    st.subheader("🚀 Procédure d'installation complète")
    st.caption("Suivez ces 4 étapes une seule fois pour installer l'application sur votre téléphone et créer votre coach IA sur mesure dans NotebookLM.")

    with st.expander("📱 Étape 1 — Installer l'application en raccourci sur smartphone", expanded=True):
        st.markdown(
            """
1. **Sur Android (Chrome) :** ouvrez le lien de cette application → menu **⋮** (en haut à droite) → **Ajouter à l'écran d'accueil** → **Installer / Ajouter**.
2. **Sur iPhone (Safari) :** ouvrez le lien → bouton **Partager** (carré avec flèche) → **Sur l'écran d'accueil**.
3. À la première ouverture, saisissez le **code d'accès partagé** et acceptez de le mémoriser dans votre navigateur (Google Password Manager / Trousseau).
"""
        )

    with st.expander("🔑 Étape 2 — Connecter Intervals.icu et votre montre", expanded=True):
        st.markdown(
            """
1. Créez ou ouvrez votre compte gratuit sur **intervals.icu** et reliez votre montre (**Paramètres → Connexions → Garmin Connect / COROS / Suunto / Polar Flow / Wahoo / Strava**).
2. **Pour recevoir vos séances sur votre montre (Garmin, Coros, Suunto) :** dans **Intervals.icu → Paramètres → Connexions**, cochez l'option d'envoi des entraînements planifiés sur la ligne de votre marque *(ex. pour Garmin : **Envoyer les entraînements planifiés depuis Intervals**, synchronisation jusqu'à 7 jours à l'avance)*.
3. **Récupérer votre clé API (1 minute) :** dans **Intervals.icu → Paramètres**, descendez jusqu'à **Paramètres développeur**, cliquez sur **Afficher / Générer** à côté de **Clé API** et copiez-la.
4. Dans le bandeau **🔑 Connexion Intervals.icu** tout en haut de cette application :
   * Saisissez votre **Prénom / Nom**.
   * Laissez **Athlete ID** sur `0` *(détection automatique)*.
   * Collez votre **Clé API Intervals.icu**.
   * *(Optionnel)* Cochez **Inclure le suivi du cycle menstruel** si vous l'avez activé sur votre compte Intervals.icu.
"""
        )

    with st.expander("⌚ Compatibilité par marque de montre (Garmin, Coros, Suunto, Polar, Apple Watch…)"):
        st.markdown(
            """
Cette application web communique exclusivement avec **Intervals.icu** : elle fonctionne donc avec la majorité des montres et compteurs GPS.

| Marque / Modèle | Bilan (activités + santé) | Envoi de séances sur la montre | Connexion dans Intervals.icu |
| :--- | :--- | :--- | :--- |
| **Garmin** *(tous modèles)* | ✅ Complet (activités, sommeil, VFC, FC repos, Body Battery) | ✅ Automatique (jusqu'à 7j à l'avance) | Directe (*Garmin Connect*) |
| **Coros** *(Pace, Apex, Vertix)* | ✅ Complet (activités, sommeil, VFC, FC repos) | ✅ Automatique vers le calendrier Coros | Directe (*COROS*) |
| **Suunto** *(Race, Vertical, 9…)* | ✅ Complet (activités + constantes santé) | ✅ Automatique (*SuuntoPlus Guides*) | Directe (*Suunto*) |
| **Polar** *(Pacer, Vantage, Grit X)* | ✅ Complet (activités, sommeil, VFC, FC repos) | ❌ Non pris en charge *(visible dans Intervals.icu uniquement)* | Directe (*Polar Flow*) |
| **Apple Watch** | ✅ Complet via l'appli **HealthFit** *(ou activités seules via Strava)* | ✅ Possible via l'appli **Watchletic** | Passerelle iOS |
| **Wahoo / Hammerhead** *(vélo)* | ✅ Activités | ✅ Automatique sur le compteur | Directe (*Wahoo* / *Hammerhead*) |
| **Autres montres** *(Amazfit, Kiprun, Huawei…)* | ⚠️ Activités uniquement via **Strava** *(sans sommeil ni VFC)* | ❌ Non pris en charge | Via *Strava* |

*Note : le fichier `Guide_Syntaxe_Intervals_Garmin` utilise la syntaxe Intervals.icu — c'est Intervals.icu qui convertit ensuite automatiquement la séance pour votre montre Garmin, Coros ou Suunto.*
"""
        )

    with st.expander("🧠 Étape 3 — Créer votre coach IA sur mesure dans NotebookLM (1 seule fois)", expanded=True):
        st.markdown(
            """
1. Ouvrez **notebooklm.google.com** et cliquez sur **+ Créer un notebook** *(carnet vierge)*.
2. **Importez les 3 fichiers de base** (**+ Ajouter des sources → Importer un fichier**) :
   * **Votre fiche profil :** remplissez l'onglet **🧩 Profil NotebookLM** *(cliquez d'abord sur **🔄 Pré-remplir mes métriques depuis Intervals.icu**)*, téléchargez `Profil_Athlete_NotebookLM_<prenom>.txt` et importez-le.
   * **Votre premier bilan :** générez votre bilan dans **📊 Bilan**, téléchargez `bilan_sante_sport_<prenom>.txt` et importez-le.
   * **Le guide de syntaxe :** importez le fichier `Guide_Syntaxe_Intervals_Garmin` *(indispensable pour que NotebookLM écrive les séances au bon format d'export)*.
3. **Configurez le chat :** dans NotebookLM, ouvrez **Configurer le chat → Personnalisé**, collez le prompt ci-dessous puis enregistrez.
4. **Ajoutez 8 à 12 sources ciblées sur vos sports :** cliquez sur **+ Ajouter des sources → Découvrir**, puis copiez-collez une par une les **3 à 5 requêtes sur mesure** générées automatiquement en bas de l'onglet **🧩 Profil NotebookLM** *(sélectionnez 2 à 3 articles pertinents par thème ; évitez de mélanger des disciplines que vous ne pratiquez pas)*.
"""
        )
        st.download_button(
            label="⬇️ Télécharger Guide_Syntaxe_Intervals_Garmin.txt (source NotebookLM)",
            data=GUIDE_SYNTAXE_NOTEBOOKLM.encode("utf-8"),
            file_name="Guide_Syntaxe_Intervals_Garmin.txt",
            mime="text/plain",
            use_container_width=True,
        )

    with st.expander("🔁 Étape 4 — Routine hebdomadaire (2 minutes)"):
        st.markdown(
            """
1. Ouvrez l'onglet **📊 Bilan** et cliquez sur **▶ Générer le bilan**.
2. Dans votre NotebookLM, supprimez l'ancien fichier bilan et importez le nouveau *(ou cliquez sur Synchroniser si vous utilisez Google Drive)*.
3. Demandez au chat d'analyser votre forme et de vous proposer vos séances de la semaine.
4. Pour envoyer une séance sur votre montre : copiez le bloc proposé, collez-le dans **📤 Séance**, cliquez sur **✨ Nettoyer le collage**, choisissez la date et la discipline puis cliquez sur **📤 Envoyer vers Intervals.icu**.
"""
        )

    st.markdown("### 💬 Paramétrage du chat NotebookLM (copier en 1 clic)")
    st.caption("À coller dans NotebookLM → **Configurer le chat → Personnalisé** :")
    st.code(
        """Tu interviens comme un data analyst sportif et un coach pluridisciplinaire expert (sports d'endurance, natation, musculation, sports collectifs ou toute autre discipline déclarée par l'athlète). Ton objectif est d'analyser les données physiologiques, les ressentis et les charges d'entraînement pour optimiser la progression, adapter les séances aux objectifs et prévenir le surentraînement ou les blessures.

Règle de priorité (Profil Athlète) :
Appuie-toi systématiquement sur la source « Profil Athlète » (disciplines, niveau, objectifs, zones, semaine type [FIXE] / [MODULABLE], antécédents de blessures, physiologie féminine/cycle menstruel si renseigné, matériel et section « Exigences de Coaching »). En cas de doute sur le ton, la longueur ou la manière de répondre, les préférences indiquées dans le Profil Athlète priment toujours sur les présentes consignes générales. Ne te base jamais sur des moyennes génériques si les valeurs personnelles de l'athlète figurent dans ses sources.

Méthode d'analyse exigée :

1. Analyse multifactorielle : Ne restitue jamais une donnée isolée. Croise systématiquement les métriques de charge et de volume (Fitness/CTL, Fatigue/ATL, Forme/TSB, charge des séances, distance, dénivelé, intensité, blocs de travail) avec les métriques de récupération et de ressenti (VFC, FC au repos, sommeil, Body Battery, RPE, note de forme et phase du cycle menstruel si renseignée).

2. Recherche de corrélations : Identifie les tendances par rapport aux valeurs habituelles de l'athlète. Par exemple, si tu observes une baisse de la VFC combinée à une hausse de la FC au repos, un sommeil dégradé ou des RPE élevés sur des séances faciles, signale un risque de fatigue accumulée ou de surentraînement — tout en distinguant, lorsque le suivi du cycle menstruel est activé, une variation hormonale normale (ex. en phase lutéale) d'une surcharge réelle.

3. Justification physiologique calibrée : Appuie toujours tes conclusions sur un lien cause-effet physiologique rigoureux, tout en adaptant le niveau de détail et le ton au « Style de réponses souhaité » dans le Profil Athlète (synthétique et droit au but si demandé, ou développé et pédagogique s'il souhaite comprendre le détail).

4. Recommandations actionnables : Conclus par des ajustements concrets pour les séances à venir (adapter l'intensité, privilégier la basse intensité, alléger le renforcement/musculation, basculer sur un sport porté ou prescrire du repos) en respectant la semaine type et les règles personnelles de l'athlète.

5. Export des séances : Lorsque l'athlète demande une séance à exporter vers Intervals.icu ou Garmin Connect, applique strictement le guide de syntaxe présent dans les sources (bloc de code brut 100 % en français, 1 seule cible par étape, sans texte parasite ni numéro de citation à l'intérieur).""",
        language="text",
    )

    st.markdown(
        """
### 🔒 Confidentialité & mise en veille
* **Aucune donnée conservée :** cette application ne possède aucune base de données ; votre clé API et vos données restent uniquement dans la mémoire temporaire de votre navigateur et sont effacées dès que vous fermez l'onglet.
* **Mise en veille gratuite :** si personne n'ouvre l'application pendant quelques jours, Streamlit Cloud la met en veille. Cliquez simplement sur le bouton bleu **« Yes, get this app back up! »** pour la réveiller en ~30 secondes.
"""
    )
