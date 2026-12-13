import base64
import io
import streamlit as st
from gtts import gTTS
from openai import OpenAI

# Configuration de la page Streamlit
st.set_page_config(page_title="NOVA -E", page_icon="🤖", layout="centered")
st.title("🤖 NOVA -E")
st.caption("Chat vocal, analyse d'images et création d'images")

# Récupération de la clé API OpenAI (depuis Streamlit Secrets ou la barre latérale)
api_key = st.secrets.get("OPENAI_API_KEY", "") if "OPENAI_API_KEY" in st.secrets else ""
with st.sidebar:
    st.header("⚙️ Configuration")
    if not api_key:
        api_key = st.text_input("Clé API OpenAI", type="password", placeholder="sk-...")
    langue_voix = st.selectbox("Langue de la voix", ["fr", "en", "es"], index=0)
    activer_voix = st.checkbox("Activer la réponse orale", value=True)

if not api_key:
    st.warning("Veuillez entrer votre clé API OpenAI dans le menu à gauche (ou dans les Secrets Streamlit) pour démarrer NOVA -E.")
    st.stop()

client = OpenAI(api_key=api_key)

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
                reponse = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=st.session_state.messages
                )
                texte_reponse = reponse.choices[0].message.content
                st.markdown(texte_reponse)
                st.session_state.messages.append({"role": "assistant", "content": texte_reponse})

                if activer_voix:
                    audio_bytes = generer_audio(texte_reponse, langue_voix)
                    st.audio(audio_bytes, format="audio/mp3", autoplay=True)

# --- ONGLET 2 : ANALYSE D'IMAGES ---
with onglet_analyse:
    st.subheader("Analyser une photo ou un document")
    fichier_image = st.file_uploader("Choisissez une image (JPG, PNG, WEBP)", type=["jpg", "jpeg", "png", "webp"])
    question_image = st.text_input("Que voulez-vous savoir sur cette image ?", value="Décris et analyse cette image en détail.")

    if fichier_image is not None:
        st.image(fichier_image, caption="Image importée", use_container_width=True)
        if st.button("🔍 Lancer l'analyse"):
            with st.spinner("NOVA -E analyse l'image..."):
                image_b64 = base64.b64encode(fichier_image.getvalue()).decode("utf-8")
                mime_type = fichier_image.type

                reponse_vision = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": question_image},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:{mime_type};base64,{image_b64}"}
                                }
                            ]
                        }
                    ]
                )
                analyse_texte = reponse_vision.choices[0].message.content
                st.success("Analyse terminée :")
                st.write(analyse_texte)

                if activer_voix:
                    audio_analyse = generer_audio(analyse_texte, langue_voix)
                    st.audio(audio_analyse, format="audio/mp3", autoplay=True)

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
                resultat_image = client.images.generate(
                    model="dall-e-3",
                    prompt=description_image,
                    size="1024x1024",
                    n=1
                )
                url_image = resultat_image.data[0].url
                st.image(url_image, caption=description_image, use_container_width=True)

                if activer_voix:
                    audio_creation = generer_audio("Voici l'image que j'ai créée pour vous.", langue_voix)
                    st.audio(audio_creation, format="audio/mp3", autoplay=True)
