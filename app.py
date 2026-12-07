import streamlit as st
from groq import Groq
from huggingface_hub import InferenceClient
from pypdf import PdfReader

st.set_page_config(page_title="ELIE IA ULTRA", page_icon="🚀", layout="wide")

client_texte = Groq(api_key=st.secrets["CLE_GROQ"])
client_media = InferenceClient(token=st.secrets["CLE_HUGGINGFACE"])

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

with st.sidebar:
    st.title("🚀 ELIE IA ULTRA")
    st.caption("Créée par Elie")
    mode = st.radio("Choisis un outil :", ["💬 Discussion & PDF", "🎨 Créer une Image", "🎬 Créer une Vidéo"])
    if st.button("🗑️ Nouvelle discussion"):
        st.session_state.messages = []
        st.rerun()

if mode == "💬 Discussion & PDF":
    st.header("💬 Discussion intelligente")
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

        messages_envoi =         messages_envoi = [{"role": "system", "content": "Tu es ELIE IA ULTRA, une IA avancee creee par Elie. Reponds toujours uniquement en francais."}]
          messages_envoi = [{"role": "system", "content": " Tu es ELIE IA ULTRA, une IA avancée créée par Elie. Réponds toujours exclusivement en français clair et naturel, sans jamais mélanger d'autres langues.".}]
                                                                                                                                                                                                                     ^
SyntaxError: invalid syntax
        for m in st.session_state.messages[:-1]:
            messages_envoi.append(m)
        demande = prompt + (f"\n\nDocument :\n{doc_texte}" if doc_texte else "")
        messages_envoi.append({"role": "user", "content": demande})

        with st.chat_message("assistant"):
            reponse = demander_a_groq(messages_envoi)
            st.markdown(reponse)
        st.session_state.messages.append({"role": "assistant", "content": reponse})

elif mode == "🎨 Créer une Image":
    st.header("🎨 Studio Image ELIE IA")
    desc = st.text_input("Décris l'image que tu veux créer :")
    if st.button("Générer l'image ✨") and desc:
        with st.spinner("Création en cours..."):
            trad = demander_a_groq([{"role": "user", "content": f"Translate to detailed English only: {desc}"}]) or desc
            for moteur in ["black-forest-labs/FLUX.1-schnell", "stabilityai/stable-diffusion-xl-base-1.0"]:
                try:
                    img = client_media.text_to_image(trad, model=moteur)
                    st.image(img, caption=desc)
                    break
                except Exception:
                    continue

elif mode == "🎬 Créer une Vidéo":
    st.header("🎬 Studio Vidéo ELIE IA")
    desc_v = st.text_input("Décris la scène de ta vidéo :")
    if st.button("Générer la vidéo 🎥") and desc_v:
        with st.spinner("Création de la vidéo (30 à 60 sec)..."):
            trad = demander_a_groq([{"role": "user", "content": f"Translate to detailed English only: {desc_v}"}]) or desc_v
            try:
                vid = client_media.text_to_video(trad, model="Wan-AI/Wan2.1-T2V-1.3B")
                st.video(vid)
            except Exception as e:
                st.error(f"Serveur vidéo occupé : {e}")

