# -*- coding: utf-8 -*-
"""
PMU Predictor Pro - Version Web (Streamlit)
Fichier : app.py
"""

import math
import requests
import streamlit as st
from datetime import datetime

# --- CONFIGURATION DE LA PAGE WEB ---
st.set_page_config(
    page_title="PMU Predictor Pro",
    page_icon="🏇",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- MOTEUR DE CALCUL (CHEVAL) ---
class Cheval:
    def __init__(self, numero, nom, jockey, musique, sexe, gains=0, age=0):
        self.numero = str(numero).strip() if numero is not None else "?"
        if self.numero == "" or self.numero == "None":
            self.numero = "?"
        self.nom = nom
        self.jockey = jockey if jockey else "Inconnu"
        self.musique = musique if musique else ""
        self.sexe = sexe if sexe else "?"
        self.gains = gains
        self.age = age
        self.score = 0
        self.regularite = 99.0

    def calcul_approfondi(self, type_course, jockeys_stars):
        """Algorithme mathématique pondéré sur 100 points maximum."""
        self.score = 0
        if not self.musique:
            self.score += 12 
            return

        musique_propre = self.musique.replace('(', ' ').replace(')', ' ')
        performances = musique_propre.split()
        
        somme_places = 0
        courses_valides = 0
        nombre_disqualifications = 0

        for perf in performances:
            if type_course == "Trot" and 'd' in perf.lower():
                nombre_disqualifications += 1
            
            for char in perf:
                if char.isdigit():
                    place = int(char)
                    if place > 0:
                        somme_places += place
                        courses_valides += 1
                    break

        # 1. CRITÈRE RÉGULARITÉ (Max 30 pts)
        if courses_valides > 0:
            self.regularite = round(somme_places / courses_valides, 2)
            if self.regularite <= 5.0:
                self.score += int(30 - (self.regularite * 3))
            else:
                self.score += 2
        else:
            self.score += 12

        # 2. CRITÈRE FORME RÉCENTE (Max 25 pts)
        if performances:
            derniere_place = performances[0]
            if '1' in derniere_place: 
                self.score += 25
            elif any(c in derniere_place for c in ['2', '3']): 
                self.score += 18
            elif any(c in derniere_place for c in ['4', '5', '6']): 
                self.score += 10
            
        if type_course == "Trot" and nombre_disqualifications >= 2:
            self.score -= 15

        # 3. CRITÈRE JOCKEY / DRIVER (Max 20 pts)
        if self.jockey.lower() in [j.lower() for j in jockeys_stars]:
            self.score += 20

        # 4. CRITÈRE CLASSE FINANCIÈRE (Max 15 pts)
        if self.gains > 200000:
            self.score += 15
        elif 80000 <= self.gains <= 200000:
            self.score += 10
        else:
            self.score += 3

        # 5. CRITÈRE DYNAMIQUE ÂGE (Max 10 pts)
        if self.age in [4, 5, 6]:
            self.score += 10
        elif self.age in [7, 8]:
            self.score += 5

# --- LOGIQUE DE RÉDUCTION PEDRO CALVETE ---
class ReducteurCalvete:
    def __init__(self):
        self.grille_8_tickets = [[1, 2, 3, 6, 9], [1, 2, 4, 5, 9], [1, 2, 4, 6, 10], [1, 3, 4, 5, 10], [1, 5, 6, 9, 10], [2, 3, 4, 9, 10], [2, 3, 5, 6, 10], [3, 4, 5, 6, 9]]
        self.grille_7_tickets = [[1, 3, 5, 6, 10], [1, 4, 5, 6, 9], [1, 2, 4, 6, 10], [1, 2, 5, 9, 10], [1, 3, 4, 9, 10], [2, 1, 3, 4, 5], [1, 2, 3, 6, 9]]
        self.grille_2_tickets = [[1, 2, 4, 5, 9], [1, 2, 4, 5, 10]]

    def generer(self, nums_8, strat_index):
        # Alignement avec la matrice originale [1,2,3,4,5,6,9,10]
        nums_adaptes = nums_8[0:6] + ["?", "?"] + nums_8[6:8]
        mapping = {1: nums_adaptes[0], 2: nums_adaptes[1], 3: nums_adaptes[2], 4: nums_adaptes[3], 5: nums_adaptes[4], 6: nums_adaptes[5], 9: nums_adaptes[6], 10: nums_adaptes[7]}
        
        grilles = self.grille_8_tickets if strat_index == 0 else (self.grille_7_tickets if strat_index == 1 else self.grille_2_tickets)
        return [[mapping[pos] for pos in g] for g in grilles]

# --- INITIALISATION DES VARIABLES SESSIONS ---
if 'liste_chevaux' not in st.session_state:
    st.session_state.liste_chevaux = []
if 'ordre_selection' not in st.session_state:
    st.session_state.ordre_selection = []

jockeys_stars = ["Raffin", "Bazire", "Soumillon", "Abrivard", "Guyon", "Barzalona", "Gelormini", "Nivard"]

# --- INTERFACE GRAPHIQUE WEB ---
st.title("🏇 PMU Predictor Pro - Web Edition")
st.markdown("---")

# --- BARRE LATÉRALE DE CONFIGURATION (SIDEBAR) ---
st.sidebar.header("⚙️ Paramètres de la Course")
discipline = st.sidebar.selectbox("Discipline", ["Trot", "Galop"])
date_saisie = st.sidebar.text_input("Date (JJMMAAAA)", datetime.now().strftime("%d%m%Y"))
reunion = st.sidebar.text_input("Réunion (ex: R1)", "R1").upper()
course = st.sidebar.text_input("Course (ex: C1)", "C1").upper()

if st.sidebar.button("🚀 IMPORTER & ANALYSER", use_container_width=True):
    with st.spinner("Connexion à l'API PMU et calcul des scores..."):
        url = f"https://offline.turfinfo.api.pmu.fr/rest/client/7/programme/{date_saisie}/{reunion}/{course}/participants"
        headers = {"User-Agent": "Mozilla/5.0"}
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                participants = res.json().get('participants', [])
                data_chevaux = []
                for p in participants:
                    num_brut = next((p.get(c) for c in ['numPari', 'numParticipant', 'numero'] if p.get(c) is not None), participants.index(p) + 1)
                    inf_jockey = p.get('jockey') or p.get('driver')
                    jockey = inf_jockey.get('nom', 'Inconnu') if isinstance(inf_jockey, dict) else (inf_jockey if inf_jockey else "Inconnu")
                    
                    c_obj = Cheval(num_brut, p.get('nom', ''), jockey, p.get('musique', ''), p.get('sexe', '?'), (p.get('gains', {}).get('totalGains', 0)/100 if p.get('gains') else 0), p.get('age', 0))
                    c_obj.calcul_approfondi(discipline, jockeys_stars)
                    data_chevaux.append(c_obj)
                
                data_chevaux.sort(key=lambda x: x.score, reverse=True)
                st.session_state.liste_chevaux = data_chevaux
                st.session_state.ordre_selection = [] # Reset selection
                st.sidebar.success("Données chargées avec succès !")
            else:
                st.sidebar.error(f"Course introuvable (Code {res.status_code})")
        except Exception as e:
            st.sidebar.error(f"Erreur de connexion : {e}")

# --- ENLEVEMENT DES ONGLETS (TABS) ---
tab1, tab2 = st.tabs(["📊 Analyse & Classement", "📚 Extension Réducteur Calvete"])

# --- ONGLET 1 : CLASSEMENT ET COMBINÉ ---
with tab1:
    if st.session_state.liste_chevaux:
        st.subheader("📋 Classement Général Trié par Performance")
        
        # Affichage sous forme de tableau propre
        for idx, c in enumerate(st.session_state.liste_chevaux, start=1):
            col_check, col_info, col_score = st.columns([1, 6, 2])
            
            with col_check:
                # Case à cocher pour sélection chronologique
                is_checked = c.numero in st.session_state.ordre_selection
                if st.checkbox(f"N° {c.numero}", value=is_checked, key=f"check_{c.numero}"):
                    if c.numero not in st.session_state.ordre_selection:
                        st.session_state.ordre_selection.append(c.numero)
                else:
                    if c.numero in st.session_state.ordre_selection:
                        st.session_state.ordre_selection.remove(c.numero)
                        
            with col_info:
                moy_txt = f"{c.regularite}/10" if c.regularite != 99.0 else "Inédit"
                st.markdown(f"**{c.nom}** ({c.age} ans - {c.sexe}) | Jockey: *{c.jockey}* | Musique: `{c.musique}` (Moy: {moy_txt})")
            
            with col_score:
                st.progress(c.score / 100)
                st.caption(f"**Score : {c.score} pts** (Rang {idx})")
            st.markdown("---")
            
        # Calculateur Combiné Classique en bas
        st.subheader("⚙️ Calculateur de Combiné Classique")
        type_pari = st.selectbox("Type de pari", ["Tiercé (3 chx)", "Quarté (4 chx)", "Quinté (5 chx)"])
        k = 3 if "Tiercé" in type_pari else (4 if "Quarté" in type_pari else 5)
        prix_base = 1.0 if k==3 else (1.3 if k==4 else 2.0)
        
        n = len(st.session_state.ordre_selection)
        if n >= k:
            nb_comb = math.comb(n, k)
            total_euro = nb_comb * prix_base
            ticket_txt = f"=== TICKET PMU GENERATION PRO ===\n📅 Course : {date_saisie} | {reunion}-{course}\n🎯 FORMULE : {type_pari} Combiné\n🏇 SELECTION ({n} chx) : {', '.join(st.session_state.ordre_selection)}\n🗂️ COMPOSITION : {nb_comb} combinaisons uniques\n💰 COUT TOTAL : {total_euro:.2f} €"
            st.text_area("Votre ticket combiné :", ticket_txt, height=150)
            st.download_button("💾 Télécharger le ticket", ticket_txt, file_name="ticket_combiné.txt")
        else:
            st.info(f"Cochez au moins {k} chevaux dans le tableau pour éditer le ticket combiné.")
    else:
        st.info("Veuillez charger une course depuis la barre latérale pour afficher l'analyse.")

# --- ONGLET 2 : SYSTÈME CALVETE ---
with tab2:
    st.subheader("📚 Matrice de Réduction Pedro Calvete")
    
    # Affichage de l'ordre de sélection
    st.markdown(f"**Ordre actuel de vos clics (Max 8) :** {st.session_state.ordre_selection}")
    
    if len(st.session_state.ordre_selection) == 8:
        st.success("Structure de 8 chevaux validée ! Prêt pour la réduction.")
        
        # Configuration visuelle de la matrice de répartition
        st.markdown("**Répartition théorique dans la matrice :**")
        cols_m = st.columns(8)
        labels_calvete = ["Pos 1 (Fav)", "Pos 2 (Fav)", "Pos 3 (Fav)", "Pos 4 (Sec)", "Pos 5 (Sec)", "Pos 6 (Sec)", "Pos 9 (Toc)", "Pos 10 (Toc)"]
        for i in range(8):
            with cols_m[i]:
                st.metric(label=labels_calvete[i], value=f"N° {st.session_state.ordre_selection[i]}")
        
        strat = st.selectbox("Sélectionnez la stratégie Calvete", [
            "1. Système Principal (8 grilles / 16€)",
            "2. Stratégie Favori Sûr (7 grilles / 14€)",
            "3. Spécial Rentabilité Maximale (2 grilles / 4€)"
        ])
        
        # Génération des tickets
        moteur_c = ReducteurCalvete()
        tickets_generes = moteur_c.generer(st.session_state.ordre_selection, ["1.", "2.", "3."].index(strat[:2]))
        
        # Rendu textuel propre
        txt_output = f"==================================================\n📅 Course du : {date_saisie} | {reunion} - {course}\n🎯 {strat.upper()}\n==================================================\n\n"
        for idx, t in enumerate(tickets_generes, start=1):
            txt_output += f" 👉 Ticket n° {idx} : [ {'  -  '.join(t)} ]\n"
            
        st.text_area("Grilles finales à reporter sur vos tickets :", txt_output, height=220)
        st.download_button("💾 Sauvegarder ce jeu Calvete (TXT)", txt_output, file_name=f"reduction_calvete_{date_saisie}.txt")
    else:
        st.warning(f"La méthode exige exactement **8 chevaux**. Vous en avez sélectionné **{len(st.session_state.ordre_selection)}** pour l'instant. Ajustez vos coches dans l'onglet Analyse.")
