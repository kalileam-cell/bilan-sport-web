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

    lignes_md = [
        f"# Journal Quotidien : Santé et Entraînement — {nom_affiche}",
        f"*Bilan généré le {horodatage_creation}*",
        "",
        f"Période consolidée automatiquement (Intervals.icu) : du {date_debut} au {date_fin}.",
        "",
    ]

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

    if progress_cb:
        progress_cb(100, "Bilan prêt !")

    return {
        "contenu": "\n".join(lignes_md),
        "nom_fichier": f"bilan_sante_sport_{slugify(nom_affiche)}.txt",
        "nb_jours_sante": len(donnees_sante),
        "nb_activites": len(donnees_activites),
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

    lignes.append("")
    return {
        "contenu": "\n".join(lignes),
        "nom_fichier": f"Profil_Athlete_NotebookLM_{slugify(nom)}.txt",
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

tab_bilan, tab_seance, tab_profil_nlm, tab_aide = st.tabs(["📊 Bilan", "📤 Séance", "🧩 Profil NotebookLM", "ℹ️ Aide"])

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
# ONGLET 2 : ENVOI DE SÉANCE
# ---------------------------------------------------------
with tab_seance:
    st.caption(
        "Collez une séance générée par NotebookLM : elle sera ajoutée à votre calendrier Intervals.icu "
        "(et poussée vers votre montre Garmin si la synchronisation Intervals → Garmin est activée)."
    )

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

# ---------------------------------------------------------
# ONGLET 3 : PROFIL INITIAL NOTEBOOKLM
# ---------------------------------------------------------
with tab_profil_nlm:
    st.caption(
        "Remplissez ce formulaire une seule fois lors de la création de votre carnet NotebookLM. "
        "Il génère une fiche complète (objectifs, zones, semaine type, santé, matériel, exigences) "
        "à importer comme source permanente en complément de votre bilan quotidien."
    )

    # Initialisation propre des champs pré-remplissables (aucune fausse valeur par défaut)
    _nlm_defaults = {
        "nlm_nom": nom_user or "",
        "nlm_sexe": "Non précisé",
        "nlm_age": None,
        "nlm_taille": None,
        "nlm_poids": None,
        "nlm_fc_max": None,
        "nlm_fc_repos": None,
        "nlm_lthr": None,
        "nlm_ftp": None,
        "nlm_zones_fc": "",
    }
    for _k, _v in _nlm_defaults.items():
        if _k not in st.session_state:
            st.session_state[_k] = _v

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
            nlm_poids_cible = st.text_input("Poids cible (optionnel)", placeholder="ex: 68")

        c7, c8 = st.columns(2)
        with c7:
            nlm_niveau = st.selectbox("Niveau général", ["Débutant", "Intermédiaire", "Confirmé", "Expert"], index=1)
        with c8:
            nlm_experience = st.text_input("Ancienneté / pratique", placeholder="ex: 5 ans de trail, club 2x/sem")

        nlm_disciplines = st.multiselect(
            "Disciplines pratiquées",
            DISCIPLINES_LISTE,
            default=["Trail", "Course à pied (route)"],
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
            nlm_vma = st.number_input("VMA (km/h)", min_value=6.0, max_value=26.0, value=None, step=0.5, placeholder="Inconnue")
        with m5:
            nlm_allure_seuil = st.text_input("Allure seuil CAP", placeholder="ex: 4:45/km")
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
        nlm_records = st.text_input("Chronos / références récentes", placeholder="ex: 10 km en 48 min, Trail 25 km 800 D+ en 2h50")

        st.subheader("3. Objectifs & Calendrier")
        o1, o2 = st.columns([2, 1])
        with o1:
            nlm_obj_nom = st.text_input("Objectif principal (Course A)", placeholder="ex: Trail 30 km, Semi-marathon d'Angers...")
        with o2:
            nlm_obj_date = st.date_input("Date de l'objectif", value=date.today() + timedelta(days=90))

        o3, o4, o5 = st.columns([1, 1, 2])
        with o3:
            nlm_obj_dist = st.number_input("Distance (km)", min_value=0.0, max_value=300.0, value=0.0, step=1.0)
        with o4:
            nlm_obj_dplus = st.number_input("Dénivelé D+ (m)", min_value=0, max_value=15000, value=0, step=50)
        with o5:
            nlm_obj_ambition = st.text_input("Objectif chrono / ambition", placeholder="ex: Finisher avec plaisir, viser < 3h30")

        nlm_obj_sec = st.text_area(
            "Objectifs secondaires (Courses B/C, défis)",
            height=70,
            placeholder="ex: 10 km en mai, sortie trail 20 km en juin...",
        )
        nlm_priorites = st.multiselect(
            "Priorités de progression",
            PRIORITES_LISTE,
            default=["Endurance fondamentale (Z2)", "Prévention des blessures / Renforcement"],
        )

        st.subheader("4. Semaine type & Contraintes")
        nlm_volume = st.text_input("Volume hebdomadaire souhaité", placeholder="ex: 3 à 4 séances / 5 à 7 h par semaine")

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
        )

        st.subheader("5. Santé, Matériel & Nutrition")
        nlm_blessures = st.text_input("Antécédents de blessures / zones fragiles", placeholder="ex: genou droit sensible, tendinite Achille en 2024, RAS...")
        nlm_contraintes_sante = st.text_input("Particularités (semelles, sommeil, contraintes pro)", placeholder="ex: semelles orthopédiques, travail posté...")
        nlm_mat_tech = st.text_input("Montre GPS, capteurs & Home Trainer", placeholder="ex: Garmin Forerunner 265, ceinture cardio, Tacx...")
        nlm_mat_sport = st.text_input("Chaussures & vélos utilisés", placeholder="ex: Chaussures trail + route, VTT, vélo route...")
        nlm_nutri = st.text_input("Habitudes nutrition / hydratation à l'effort", placeholder="ex: boisson isotonique, gommes/gels, estomac sensible...")

        with st.expander("🌸 Suivi du cycle menstruel (optionnel — athlètes féminines)", expanded=(st.session_state.get("nlm_sexe") == "Femme")):
            cy1, cy2 = st.columns([2, 1])
            with cy1:
                nlm_cycle_suivi = st.selectbox("Prise en compte par le coach IA", OPTIONS_SUIVI_CYCLE, index=0)
            with cy2:
                nlm_cycle_duree = st.number_input("Durée moy. (jours)", min_value=20, max_value=45, value=None, step=1, placeholder="ex: 28")
            nlm_cycle_symptomes = st.text_area(
                "Symptômes & ressenti habituel selon les phases",
                height=70,
                placeholder="ex: fatigue / crampes J1-J2, meilleure tolérance à l'intensité en phase folliculaire, sommeil plus léger en fin de phase lutéale...",
            )
            nlm_cycle_adaptation = st.checkbox("Adapter l'intensité des séances proposées selon la phase du cycle", value=True)

        st.subheader("6. Exigences de coaching (IA NotebookLM)")
        nlm_style = st.selectbox(
            "Ton & niveau de détail souhaité",
            [
                "Direct, pragmatique et synthétique",
                "Pédagogique et détaillé (expliquer le pourquoi)",
                "Exigeant et orienté performance",
                "Bienveillant, progressif et axé plaisir / santé",
            ],
        )
        nlm_exigences = st.text_area(
            "Autres consignes pour votre coach IA",
            height=70,
            placeholder="ex: Toujours proposer un plan B plus court si fatigue, rappeler les étirements, adapter en cas de chaleur...",
        )

        generer_fiche = st.form_submit_button("🧩 Générer ma fiche Profil NotebookLM", type="primary", use_container_width=True)

    if generer_fiche:
        fiche = generer_document_profil_notebooklm({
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
        })
        st.session_state.dernier_profil_nlm = fiche
        st.success("✅ Votre fiche Profil NotebookLM est prête ! Téléchargez-la ou copiez-la pour l'ajouter comme source dans votre carnet.")

    if st.session_state.dernier_profil_nlm:
        fiche = st.session_state.dernier_profil_nlm
        st.download_button(
            label=f"⬇️ Télécharger {fiche['nom_fichier']}",
            data=fiche["contenu"].encode("utf-8"),
            file_name=fiche["nom_fichier"],
            mime="text/plain",
            use_container_width=True,
        )
        with st.expander("📄 Aperçu / Copier la fiche (icône de copie en haut à droite)"):
            st.code(fiche["contenu"], language="markdown")

# ---------------------------------------------------------
# ONGLET 4 : AIDE
# ---------------------------------------------------------
with tab_aide:
    st.markdown(
        """
### Comment obtenir sa clé API Intervals.icu (1 minute)
1. Connectez-vous sur **intervals.icu** puis ouvrez **Paramètres**.
2. Descendez jusqu'à la section **Paramètres développeur**.
3. Cliquez sur **Générer / Afficher** à côté de **Clé API** et copiez-la.
4. Laissez **Athlete ID** sur `0` (Intervals.icu reconnaît automatiquement votre compte).

### Envoyer les séances vers votre montre Garmin
Dans **Intervals.icu → Paramètres → Connexions → Garmin Connect**, cochez la case
**Envoyer les entraînements planifiés depuis Intervals**. Toute séance envoyée ici
apparaîtra automatiquement sur votre montre (jusqu'à 7 jours à l'avance).

### Créer votre propre coach IA dans NotebookLM (1 seule fois)
1. Ouvrez la copie du carnet modèle partagé et dupliquez-la (ou créez un nouveau carnet sur **notebooklm.google.com**).
2. Remplissez l'onglet **🧩 Profil NotebookLM** de cette application, puis téléchargez le fichier `Profil_Athlete_NotebookLM_....txt`.
3. Dans NotebookLM, cliquez sur **+ Ajouter des sources → Importer un fichier** et ajoutez votre fiche profil (une seule fois, à mettre à jour seulement quand vos objectifs ou vos zones changent).
4. Chaque semaine, générez votre bilan dans l'onglet **📊 Bilan** et remplacez la source bilan dans NotebookLM pour obtenir des analyses et des séances sur mesure.

### Paramétrage du chat NotebookLM (à copier dans Configurer le chat → Personnalisé)
"""
    )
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
### Confidentialité
Cette application ne possède aucune base de données : votre clé API et vos données
restent uniquement dans la mémoire temporaire de votre navigateur et sont effacées
dès que vous fermez l'onglet.
"""
    )
