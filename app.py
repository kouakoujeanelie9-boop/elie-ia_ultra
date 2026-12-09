import random
import urllib.parse
import requests
import streamlit as st
from groq import Groq
from pypdf import PdfReader

st.set_page_config(page_title="ELIE IA ULTRA", page_icon="🚀", layout="wide")

# Masquer l'icône GitHub et le footer
st.markdown("""
    <style>
    [data-testid="stToolbar"] {visibility: hidden !important;}
    #MainMenu {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    </style>
""", unsafe_allow_html=True)

client_texte = Groq(api_key=st.secrets["CLE_GROQ"])

mots_interdits = ["whisper", "guard", "orpheus", "tts", "playai", "distil"]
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
    return "Erreur de connexion."

st.title("🚀 ELIE IA ULTRA")
st.caption("Intelligence Artificielle créée par Elie")

# 3 ONGLETS TOUJOURS VISIBLES AU MILIEU DE L'ÉCRAN
onglet_chat, onglet_image, onglet_voix = st.tabs([
    "💬 Discussion & PDF",
    "🎨 Créer une Image",
    "🗣️ Faire parler ELIE IA"
])

# ONGLET 1 : DISCUSSION & PDF
with onglet_chat:
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🗑️ Nouvelle discussion"):
            st.session_state.messages = []
            st.rerun()

    fichier = st.file_uploader("Joindre un fichier PDF ou TXT (optionnel)", type=["pdf", "txt"])
    doc_texte = ""
    if fichier:
        if fichier.name.endswith(".pdf"):
            lecteur = PdfReader(fichier)
            doc_texte = "\n".join([p.extract_text() for p in lecteur.pages])[:12000]
        else:
            doc_texte = fichier.read().decode("utf-8", errors="ignore")[:12000]
        st.success("Document chargé !")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Écris ton message à ELIE IA ULTRA..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        messages_envoi = [{"role": "system", "content": "Tu es ELIE IA ULTRA, une IA avancee creee par Elie. Reponds toujours uniquement en francais."}]
        for m in st.session_state.messages[:-1]:
            messages_envoi.append(m)
        demande = prompt + (f"\n\nDocument :\n{doc_texte}" if doc_texte else "")
        messages_envoi.append({"role": "user", "content": demande})

        with st.chat_message("assistant"):
            reponse = demander_a_groq(messages_envoi)
            st.markdown(reponse)
        st.session_state.messages.append({"role": "assistant", "content": reponse})

# ONGLET 2 : CRÉER UNE IMAGE
with onglet_image:
    st.subheader("🎨 Studio Image ELIE IA (Vraie HD)")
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
                        file_name="elie_ia_hd.jpg",
                        mime="image/jpeg"
                    )
                else:
                    st.error(f"Erreur serveur image (code {reponse_img.status_code}) : {reponse_img.text[:200]}")
            except Exception as e:
                st.error(f"Erreur réseau : {e}")

# ONGLET 3 : FAIRE PARLER ELIE IA
with onglet_voix:
    st.subheader("🗣️ Studio Vocal ELIE IA")
    texte_vocal = st.text_area("Écris le texte que tu veux faire lire à voix haute par ELIE IA (max 200 caractères) :")
    if st.button("Générer la voix 🔊") and texte_vocal:
        with st.spinner("Création de la voix en français..."):
            try:
                texte_court = urllib.parse.quote(texte_vocal[:200])
                domaine_tts = "translate.google" + ".com"
                url_tts = f"https://{domaine_tts}/translate_tts?ie=UTF-8&q={texte_court}&tl=fr&client=tw-ob"
                rep_audio = requests.get(url_tts, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
                if rep_audio.status_code == 200:
                    st.audio(rep_audio.content, format="audio/mp3")
                else:
                    st.error("Impossible de générer la voix pour le moment.")
            except Exception as e:
                st.error(f"Erreur audio : {e}")
