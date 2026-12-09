import base64
import os
import random
import urllib.parse
import requests
import streamlit as st
from duckduckgo_search import DDGS
from groq import Groq
from pypdf import PdfReader

icone_app = "logo.png" if os.path.exists("logo.png") else "✨"
st.set_page_config(page_title="NOVA-E - Intelligence Artificielle", page_icon=icone_app, layout="wide")

st.markdown("""
    <style>
    [data-testid="stToolbar"] {visibility: hidden !important;}
    #MainMenu {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    </style>
""", unsafe_allow_html=True)

client_texte = Groq(api_key=st.secrets["CLE_GROQ"])

mots_interdits = ["whisper", "guard", "orpheus", "tts", "playai", "distil", "vision"]
modeles_dispos = [
    m.id for m in client_texte.models.list().data 
    if not any(mot in m.id.lower() for mot in mots_interdits)
]

def demander_a_groq(messages):
    for modele in modeles_dispos:
        try:
            rep = client_texte.chat.completions.create(model=modele, messages=messages)
            return rep.choices[0].message.content
        except Exception:
            continue
    return "Erreur de connexion temporaire."

def transcrire_voix_whisper(audio_file):
    try:
        transcription = client_texte.audio.transcriptions.create(
            file=("vocal.wav", audio_file.getvalue()),
            model="whisper-large-v3-turbo",
            language="fr"
        )
        return transcription.text
    except Exception:
        return ""

def generer_audio_fr(texte):
    try:
        texte_propre = texte.replace("*", "").replace("#", "")[:200]
        texte_court = urllib.parse.quote(texte_propre)
        domaine_tts = "translate.google" + ".com"
        url_tts = f"https://{domaine_tts}/translate_tts?ie=UTF-8&q={texte_court}&tl=fr&client=tw-ob"
        rep_audio = requests.get(url_tts, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        if rep_audio.status_code == 200:
            return rep_audio.content
    except Exception:
        pass
    return None

def rechercher_sur_le_web(requete):
    try:
        with DDGS() as ddgs:
            resultats = list(ddgs.text(requete, region="fr-fr", max_results=4))
            if not resultats:
                return ""
            resume = "\n".join([f"- {r['title']} : {r['body']}" for r in resultats])
            return f"\n\n[Infos récentes trouvées sur Internet] :\n{resume}"
    except Exception:
        return ""

def analyser_image_envoyee(fichier_img, question):
    img_b64 = base64.b64encode(fichier_img.getvalue()).decode("utf-8")
    for modele_vision in ["llama-3.2-90b-vision-preview", "llama-3.2-11b-vision-preview"]:
        try:
            rep = client_texte.chat.completions.create(
                model=modele_vision,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Réponds en français : {question}"},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                    ]
                }]
            )
            return rep.choices[0].message.content
        except Exception:
            continue
    return "Désolé, le serveur d'analyse photo est occupé pour le moment."

if os.path.exists("logo.png"):
    col_logo, col_titre = st.columns([1, 8])
    with col_logo:
        st.image("logo.png", width=70)
    with col_titre:
        st.title("NOVA-E")
        st.caption("Intelligence Artificielle créée par Elie")
else:
    st.title("✨ NOVA-E")
    st.caption("Intelligence Artificielle créée par Elie")

onglet_chat, onglet_image, onglet_voix = st.tabs([
    "💬 Discussion, Vocal & Fichiers",
    "🎨 Créer une Image",
    "🗣️ Faire parler NOVA-E"
])

with onglet_chat:
    col1, col2 = st.columns([3, 1])
    with col1:
        recherche_web = st.toggle("🌐 Recherche Internet en temps réel", value=True)
    with col2:
        if st.button("🗑️ Nouvelle discussion"):
            st.session_state.messages = []
            st.session_state.dernier_audio = None
            st.rerun()

    fichier = st.file_uploader("Joindre un fichier PDF, TXT ou une Photo (JPG/PNG) :", type=["pdf", "txt", "jpg", "jpeg", "png"])
    doc_texte = ""
    est_photo = False

    if fichier:
        if fichier.type in ["image/jpeg", "image/png", "image/jpg"]:
            est_photo = True
            st.image(fichier, width=250, caption="Photo prête à être analysée")
        elif fichier.name.endswith(".pdf"):
            lecteur = PdfReader(fichier)
            doc_texte = "\n".join([p.extract_text() for p in lecteur.pages])[:12000]
            st.success("Document PDF chargé !")
        else:
            doc_texte = fichier.read().decode("utf-8", errors="ignore")[:12000]
            st.success("Fichier texte chargé !")

    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "dernier_audio" not in st.session_state:
        st.session_state.dernier_audio = None

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "audio" in msg and msg["audio"]:
                st.audio(msg["audio"], format="audio/mp3")

    audio_enregistre = st.audio_input("🎙️ Parler au micro à NOVA-E")
    prompt_texte = st.chat_input("Écris ton message à NOVA-E...")

    prompt_final = None
    est_message_vocal = False

    if audio_enregistre is not None and audio_enregistre != st.session_state.dernier_audio:
        st.session_state.dernier_audio = audio_enregistre
        with st.spinner("Écoute de ta voix..."):
            texte_transcrit = transcrire_voix_whisper(audio_enregistre)
            if texte_transcrit:
                prompt_final = texte_transcrit
                est_message_vocal = True
            else:
                st.warning("Je n'ai pas bien entendu, essaie de parler plus près du micro.")
    elif prompt_texte:
        prompt_final = prompt_texte

    if prompt_final:
        st.session_state.messages.append({"role": "user", "content": prompt_final})
        with st.chat_message("user"):
            st.markdown(prompt_final)

        with st.chat_message("assistant"):
            if est_photo:
                with st.spinner("Analyse de ta photo en cours..."):
                    reponse = analyser_image_envoyee(fichier, prompt_final)
                    st.markdown(reponse)
            else:
                with st.spinner("Réflexion en cours..."):
                    contexte_sup = ""
                    if doc_texte:
                        contexte_sup += f"\n\nDocument :\n{doc_texte}"
                    elif recherche_web:
                        contexte_sup += rechercher_sur_le_web(prompt_final)

                    messages_envoi = [{
                        "role": "system",
                        "content": "Tu es NOVA-E, une intelligence artificielle avancée créée par Elie. Réponds toujours uniquement en français de manière claire et complète. Utilise les infos Internet récentes si elles sont fournies."
                    }]
                    for m in st.session_state.messages[:-1]:
                        messages_envoi.append({"role": m["role"], "content": m["content"]})
                    messages_envoi.append({"role": "user", "content": prompt_final + contexte_sup})

                    reponse = demander_a_groq(messages_envoi)
                    st.markdown(reponse)

            audio_reponse = None
            if est_message_vocal:
                audio_reponse = generer_audio_fr(reponse)
                if audio_reponse:
                    st.audio(audio_reponse, format="audio/mp3", autoplay=True)

        st.session_state.messages.append({"role": "assistant", "content": reponse, "audio": audio_reponse})

with onglet_image:
    st.subheader("🎨 Studio Image NOVA-E (Vraie HD)")
    desc = st.text_input("Décris précisément l'image que tu veux créer :")
    style = st.selectbox("Choisis le style de l'image :", [
        "Photo réaliste haute qualité",
        "Animation 3D style Pixar",
        "Illustration / Dessin numérique",
        "Logo moderne professionnel"
    ])
    if st.button("Générer l'image ✨") and desc:
        with st.spinner("Création de l'image HD en cours..."):
            consigne = (
                "Translate the following French image description into a clear, literal English prompt. "
                "Do not add introductory words or quotes. Only output the English prompt: "
                f"{desc} ({style})"
            )
            trad = demander_a_groq([{"role": "user", "content": consigne}]) or desc
            trad = trad.strip().strip('"')
            
            prompt_encode = urllib.parse.quote(trad)
            graine = random.randint(1, 999999)
            domaine_hd = "gen.pollinations" + ".ai"
            url_image = f"https://{domaine_hd}/image/{prompt_encode}?model=flux&width=1024&height=1024&seed={graine}&nologo=true"
            headers = {"Authorization": f"Bearer {st.secrets['CLE_POLLINATIONS']}"}
            
            try:
                reponse_img = requests.get(url_image, headers=headers, timeout=60)
                if reponse_img.status_code == 200:
                    st.image(reponse_img.content, caption=desc, width=600)
                    st.download_button(
                        label="⬇️ Télécharger l'image HD",
                        data=reponse_img.content,
                        file_name="novae_image_hd.jpg",
                        mime="image/jpeg"
                    )
                else:
                    st.error(f"Erreur serveur image (code {reponse_img.status_code}) : {reponse_img.text[:200]}")
            except Exception as e:
                st.error(f"Erreur réseau : {e}")

with onglet_voix:
    st.subheader("🗣️ Studio Vocal NOVA-E")
    texte_vocal = st.text_area("Écris le texte que tu veux faire lire à voix haute par NOVA-E (max 200 caractères) :")
