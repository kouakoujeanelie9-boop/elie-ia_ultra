import base64
import io
import urllib.parse
import requests
import streamlit as st
from groq import Groq
from gtts import gTTS
from PIL import Image

# Configuration de la page Streamlit
st.set_page_config(page_title="NOVA -E", page_icon="🤖", layout="centered")
st.title("🤖 NOVA -E")
st.caption("Chat vocal, analyse d'images et création d'images")

# Récupération de vos clés depuis Streamlit Secrets
cle_groq = st.secrets.get("CLE_GROQ", "")
cle_pollinations = st.secrets.get("CLE_POLLINATIONS", "")

with st.sidebar:
    st.header("⚙️ Configuration")
    langue_voix = st.selectbox("Langue de la voix", ["fr", "en", "es"], index=0)
    activer_voix = st.checkbox("Activer la réponse orale", value=True)

if not cle_groq:
    st.error("La clé `CLE_GROQ` est manquante dans les Secrets Streamlit.")
    st.stop()

client_groq = Groq(api_key=cle_groq)

# Fonction pour générer l'audio (Text-to-Speech)
def generer_audio(texte: str, lang: str = "fr") -> io.BytesIO:
    tts = gTTS(text=texte, lang=lang)
    audio_fp = io.BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    return audio_fp

# Onglets pour les 3 fonctionnalités
onglet_chat, onglet_analyse, onglet_creation = st.tabs([
    "💬 Discussion & Voix",
    "👁️ Analyser une image",
    "🎨 Créer une image"
])

# --- ONGLET 1 : CHAT & RÉPONSE ORALE ---
with onglet_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "system",
                "content": "Tu es NOVA -E, une intelligence artificielle avancée, serviable et précise. Tu réponds toujours en français de manière claire et naturelle."
            }
        ]

    for msg in st.session_state.messages:
        if msg["role"] != "system":
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    prompt = st.chat_input("Posez votre question à NOVA -E...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("NOVA -E réfléchit..."):
                try:
                    reponse = client_groq.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=st.session_state.messages
                    )
                    texte_reponse = reponse.choices[0].message.content
                    st.markdown(texte_reponse)
                    st.session_state.messages.append({"role": "assistant", "content": texte_reponse})

                    if activer_voix:
                        audio_bytes = generer_audio(texte_reponse, langue_voix)
                        st.audio(audio_bytes, format="audio/mp3", autoplay=True)
                except Exception as e:
                    st.error(f"Erreur chat : {e}")

# --- ONGLET 2 : ANALYSE D'IMAGES ---
with onglet_analyse:
    st.subheader("Analyser une photo ou un document")
    fichier_image = st.file_uploader("Choisissez une image (JPG, PNG, WEBP)", type=["jpg", "jpeg", "png", "webp"])
    question_image = st.text_input("Que voulez-vous savoir sur cette image ?", value="Décris et analyse cette image en détail en français.")

    if fichier_image is not None:
        st.image(fichier_image, caption="Image importée", use_container_width=True)
        if st.button("🔍 Lancer l'analyse"):
            with st.spinner("NOVA -E analyse l'image..."):
                try:
                    # Compression automatique pour respecter la limite de taille de Groq
                    img = Image.open(fichier_image).convert("RGB")
                    img.thumbnail((1024, 1024))
                    buffer = io.BytesIO()
                    img.save(buffer, format="JPEG", quality=85)
                    image_b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

                    # Liste des modèles Vision Groq testés par ordre de priorité
                    modeles_vision = [
                        "llama-3.2-90b-vision-preview",
                        "llama-3.2-11b-vision-preview",
                        "meta-llama/llama-4-maverick-17b-128e-instruct"
                    ]

                    reponse_vision = None
                    derniere_erreur = None

                    for modele in modeles_vision:
                        try:
                            reponse_vision = client_groq.chat.completions.create(
                                model=modele,
                                messages=[
                                    {
                                        "role": "user",
                                        "content": [
                                            {"type": "text", "text": question_image},
                                            {
                                                "type": "image_url",
                                                "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}
                                            }
                                        ]
                                    }
                                ]
                            )
                            break
                        except Exception as err:
                            derniere_erreur = err
                            continue

                    if reponse_vision is None:
                        raise derniere_erreur

                    analyse_texte = reponse_vision.choices[0].message.content
                    st.success("Analyse terminée :")
                    st.write(analyse_texte)

                    if activer_voix:
                        audio_analyse = generer_audio(analyse_texte, langue_voix)
                        st.audio(audio_analyse, format="audio/mp3", autoplay=True)

                except Exception as e:
                    st.error(f"Erreur analyse : {e}")

# --- ONGLET 3 : CRÉATION D'IMAGES ---
with onglet_creation:
    st.subheader("Générer une image avec NOVA -E")
    description_image = st.text_area(
        "Décrivez l'image que vous souhaitez créer :",
        placeholder="Ex : Un lion futuriste en armure dorée au coucher du soleil, style réaliste 4K"
    )

    if st.button("✨ Générer l'image"):
        if not description_image.strip():
            st.warning("Veuillez écrire une description d'abord.")
        else:
            with st.spinner("NOVA -E crée l'image..."):
                try:
                    prompt_encode = urllib.parse.quote(description_image)
                    url_pollinations = f"https://image.pollinations.ai/prompt/{prompt_encode}?width=1024&height=1024&nologo=true"
                    headers = {}
                    if cle_pollinations:
                        headers["Authorization"] = f"Bearer {cle_pollinations}"

                    res = requests.get(url_pollinations, headers=headers, timeout=60)
                    if res.status_code == 200:
                        st.image(res.content, caption=description_image, use_container_width=True)
                        if activer_voix:
                            audio_creation = generer_audio("Voici l'image que j'ai créée pour vous.", langue_voix)
                            st.audio(audio_creation, format="audio/mp3", autoplay=True)
                    else:
                        st.error(f"Erreur création image (code {res.status_code}).")
                except Exception as e:
                    st.error(f"Erreur création : {e}")
