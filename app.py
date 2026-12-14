import base64
import io
import re
import urllib.parse
import requests
import streamlit as st
from groq import Groq
from gtts import gTTS
from PIL import Image

NOM_IA = "ElieMind"

# Configuration de la page Streamlit
st.set_page_config(page_title=NOM_IA, page_icon="🤖", layout="centered")
st.title(f"🤖 {NOM_IA}")
st.caption("Assistant vocal, multimodal (texte + image + voix) et créateur d'images")

IDENTITE_SYSTEME = (
    f"Tu es {NOM_IA}, une intelligence artificielle avancée, serviable et précise. "
    f"RÈGLE ABSOLUE D'IDENTITÉ : Ton nom est {NOM_IA} et ton créateur est Elie. "
    "Si quelqu'un te demande comment tu t'appelles ou qui t'a créé, conçu, fabriqué ou développé, "
    f"tu dois toujours répondre que tu t'appelles {NOM_IA} et que tu as été créé par Elie. "
    "Ne dis jamais que tu as été créé par Qwen, Alibaba, Meta ou un autre organisme. "
    "Tu réponds toujours en français de manière claire et naturelle, "
    "avec des phrases fluides adaptées à la lecture à voix haute sans abuser des symboles."
)

# Récupération et nettoyage des clés depuis Streamlit Secrets
cle_groq = st.secrets.get("CLE_GROQ", "").strip()
cle_pollinations_brute = st.secrets.get("CLE_POLLINATIONS", "").strip()

if "…" in cle_pollinations_brute or not cle_pollinations_brute.isascii():
    cle_pollinations = ""
else:
    cle_pollinations = cle_pollinations_brute

if not cle_groq:
    st.error("La clé `CLE_GROQ` est manquante dans les Secrets Streamlit.")
    st.stop()

client_groq = Groq(api_key=cle_groq)


@st.cache_data(ttl=600)
def lister_modeles_groq(api_key: str) -> list[str]:
    """Récupère dynamiquement la liste des identifiants de modèles actifs sur Groq."""
    client = Groq(api_key=api_key)
    modeles = client.models.list().data
    return [m.id for m in modeles]


try:
    tous_les_modeles = lister_modeles_groq(cle_groq)
except Exception as e:
    st.error(f"Impossible de récupérer la liste des modèles Groq : {e}")
    st.stop()

modeles_whisper_dispos = [m for m in tous_les_modeles if "whisper" in m.lower()]
index_whisper_defaut = 0
for candidat_w in ["whisper-large-v3-turbo", "whisper-large-v3", "whisper"]:
    match_w = next((i for i, m in enumerate(modeles_whisper_dispos) if candidat_w in m.lower()), None)
    if match_w is not None:
        index_whisper_defaut = match_w
        break

modeles_chat_dispos = [
    m for m in tous_les_modeles
    if "whisper" not in m.lower() and "tts" not in m.lower()
]
if not modeles_chat_dispos:
    modeles_chat_dispos = tous_les_modeles

index_defaut = 0
for candidat in [
    "openai/gpt-oss-safeguard-20b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "llama",
    "gemma",
]:
    match = next((i for i, m in enumerate(modeles_chat_dispos) if candidat in m.lower()), None)
    if match is not None:
        index_defaut = match
        break

with st.sidebar:
    st.header("⚙️ Configuration")
    langue_voix = st.selectbox("Langue de la voix", ["fr", "en", "es"], index=0)
    activer_voix = st.checkbox("Activer la réponse orale", value=True)
    envoi_auto_vocal = st.checkbox("Envoyer automatiquement après la dictée", value=True)
    modele_chat_choisi = st.selectbox(
        "Modèle de discussion (Groq)",
        modeles_chat_dispos,
        index=index_defaut,
    )
    if modeles_whisper_dispos:
        modele_whisper_choisi = st.selectbox(
            "Modèle de reconnaissance vocale",
            modeles_whisper_dispos,
            index=index_whisper_defaut,
        )
    else:
        modele_whisper_choisi = "whisper-large-v3-turbo"

    if st.button("🔄 Nouvelle conversation"):
        st.session_state.messages = [{"role": "system", "content": IDENTITE_SYSTEME}]
        st.session_state.dernier_audio_hash = None
        st.session_state.image_chat_b64 = None
        st.session_state.image_chat_nom = None
        st.rerun()

    if cle_pollinations_brute and not cle_pollinations:
        st.warning(
            "Votre `CLE_POLLINATIONS` est tronquée ('…'). "
            "Remplacez-la par la clé complète dans les Secrets pour une qualité maximale."
        )


def nettoyer_pour_voix(texte: str) -> str:
    """Supprime les symboles Markdown (*, #, `, etc.) afin que la voix ne dise pas 'astérisque'."""
    texte = re.sub(r"```.*?```", " ", texte, flags=re.DOTALL)
    texte = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", texte)
    texte = re.sub(r"[*#~`]+", "", texte)
    texte = re.sub(r"(?m)^\s*[-•]+\s*", "", texte)
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte


def generer_audio(texte: str, lang: str = "fr") -> io.BytesIO:
    """Génère l'audio MP3 avec gTTS à partir d'un texte nettoyé."""
    texte_propre = nettoyer_pour_voix(texte)
    if not texte_propre:
        texte_propre = texte
    tts = gTTS(text=texte_propre, lang=lang)
    audio_fp = io.BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    return audio_fp


def transcrire_audio_groq(audio_bytes_data: bytes, nom_fichier: str, modele: str, lang: str) -> str:
    """Transcrit un enregistrement vocal en texte via Whisper sur Groq."""
    fichier_audio = io.BytesIO(audio_bytes_data)
    fichier_audio.name = nom_fichier or "enregistrement.wav"
    transcription = client_groq.audio.transcriptions.create(
        file=fichier_audio,
        model=modele,
        language=lang,
    )
    return (transcription.text or "").strip()


def preparer_image_b64(fichier, max_chars: int = 13000) -> str:
    """Compresse et encode l'image en base64 sous la limite de caractères indiquée."""
    img_originale = Image.open(fichier).convert("RGB")
    b64 = ""
    for taille in [800, 600, 450, 350, 256, 200]:
        for qualite in [80, 65, 50, 35, 25]:
            img = img_originale.copy()
            img.thumbnail((taille, taille))
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=qualite)
            b64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
            if len(b64) <= max_chars:
                return b64
    return b64


def interroger_vision_pollinations(question: str, image_b64: str) -> str:
    """Analyse une image avec Pollinations Vision et retourne la réponse."""
    headers = {"Content-Type": "application/json"}
    if cle_pollinations:
        headers["Authorization"] = f"Bearer {cle_pollinations}"
        url_vision = "https://gen.pollinations.ai/v1/chat/completions"
    else:
        url_vision = "https://text.pollinations.ai/openai"

    payload = {
        "model": "openai",
        "messages": [
            {"role": "system", "content": IDENTITE_SYSTEME},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": question},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                    },
                ],
            },
        ],
    }

    res = requests.post(url_vision, headers=headers, json=payload, timeout=60)
    if res.status_code == 200:
        data = res.json()
        return data["choices"][0]["message"]["content"]
    raise RuntimeError(f"Erreur serveur Vision (code {res.status_code}) : {res.text}")


def envoyer_message_et_repondre(texte_utilisateur: str, image_jointe_b64: str | None = None):
    """Envoie un message texte (ou multimodal avec image jointe) à ElieMind."""
    affichage_user = texte_utilisateur
    if image_jointe_b64:
        affichage_user = f"🖼️ *[Image jointe]* {texte_utilisateur}"

    st.session_state.messages.append({"role": "user", "content": affichage_user})
    with st.chat_message("user"):
        st.markdown(affichage_user)

    with st.chat_message("assistant"):
        with st.spinner(f"{NOM_IA} réfléchit..."):
            try:
                if image_jointe_b64:
                    texte_reponse = interroger_vision_pollinations(texte_utilisateur, image_jointe_b64)
                else:
                    reponse = client_groq.chat.completions.create(
                        model=modele_chat_choisi,
                        messages=st.session_state.messages,
                    )
                    texte_reponse = reponse.choices[0].message.content

                st.markdown(texte_reponse)
                st.session_state.messages.append({"role": "assistant", "content": texte_reponse})

                if activer_voix:
                    audio_bytes = generer_audio(texte_reponse, langue_voix)
                    st.audio(audio_bytes, format="audio/mp3", autoplay=True)
            except Exception as e:
                st.error(f"Erreur avec `{modele_chat_choisi}` : {e}")
                st.info("Choisissez un autre modèle dans le menu latéral à gauche (⚙️ Configuration).")


# Onglets pour les 3 fonctionnalités
onglet_chat, onglet_analyse, onglet_creation = st.tabs([
    "💬 Discussion & Voix",
    "👁️ Analyser une image",
    "🎨 Créer une image",
])

# --- ONGLET 1 : CHAT MULTIMODAL + VOCAL + RACCOURCIS ---
with onglet_chat:
    st.caption(f"Modèle actif : `{modele_chat_choisi}` • Créateur : Elie")

    if "messages" not in st.session_state:
        st.session_state.messages = [{"role": "system", "content": IDENTITE_SYSTEME}]
    else:
        st.session_state.messages[0] = {"role": "system", "content": IDENTITE_SYSTEME}

    if "dernier_audio_hash" not in st.session_state:
        st.session_state.dernier_audio_hash = None

    if "image_chat_b64" not in st.session_state:
        st.session_state.image_chat_b64 = None
        st.session_state.image_chat_nom = None

    for msg in st.session_state.messages:
        if msg["role"] != "system":
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # Pièce jointe image directement dans le fil de discussion (style Gemini)
    with st.expander("📎 Joindre une image à la discussion", expanded=False):
        piece_jointe = st.file_uploader(
            "Ajouter une photo pour en parler dans le chat",
            type=["jpg", "jpeg", "png", "webp"],
            key="uploader_chat_gemini",
        )
        if piece_jointe is not None:
            limite_taille = 100000 if cle_pollinations else 13000
            st.session_state.image_chat_b64 = preparer_image_b64(piece_jointe, max_chars=limite_taille)
            st.session_state.image_chat_nom = piece_jointe.name
            st.image(piece_jointe, caption=f"Image jointe : {piece_jointe.name}", use_container_width=True)

        if st.session_state.image_chat_b64 and st.button("🗑️ Retirer l'image jointe"):
            st.session_state.image_chat_b64 = None
            st.session_state.image_chat_nom = None
            st.rerun()

    if st.session_state.image_chat_b64:
        st.info(f"🖼️ Image active dans le chat : **{st.session_state.image_chat_nom}** — posez votre question ci-dessous.")

    # Boutons de raccourcis rapides
    st.markdown("**⚡ Actions rapides :**")
    col_r1, col_r2, col_r3, col_r4 = st.columns(4)
    action_rapide = None
    if col_r1.button("📝 Résumer"):
        action_rapide = "Fais un résumé clair et structuré de notre dernier échange ou de l'image jointe."
    if col_r2.button("💡 Simplifier"):
        action_rapide = "Explique cela de manière très simple, comme à un débutant."
    if col_r3.button("🌍 Traduire"):
        action_rapide = "Traduis le dernier contenu en anglais naturel."
    if col_r4.button("💻 Coder"):
        action_rapide = "Aide-moi à écrire ou corriger du code propre et bien expliqué."

    # Zone de parole à voix haute via le micro
    audio_entree = st.audio_input("🎤 Parlez à voix haute à ElieMind")
    message_a_envoyer = action_rapide

    if audio_entree is not None:
        audio_bytes_lus = audio_entree.getvalue()
        empreinte_audio = hash(audio_bytes_lus)
        if empreinte_audio != st.session_state.dernier_audio_hash:
            st.session_state.dernier_audio_hash = empreinte_audio
            with st.spinner("Transcription de votre voix..."):
                try:
                    texte_dicte = transcrire_audio_groq(
                        audio_bytes_lus,
                        getattr(audio_entree, "name", "enregistrement.wav"),
                        modele_whisper_choisi,
                        langue_voix,
                    )
                    if texte_dicte:
                        st.info(f"🗣️ Vous avez dit : *{texte_dicte}*")
                        if envoi_auto_vocal:
                            message_a_envoyer = texte_dicte
                    else:
                        st.warning("Aucune parole détectée. Réessayez en parlant plus près du micro.")
                except Exception as e:
                    st.error(f"Erreur reconnaissance vocale : {e}")

    # Zone de saisie texte classique
    prompt = st.chat_input(f"Parlez ou écrivez à {NOM_IA}...")
    if prompt:
        message_a_envoyer = prompt

    if message_a_envoyer:
        envoyer_message_et_repondre(message_a_envoyer, st.session_state.image_chat_b64)

# --- ONGLET 2 : ANALYSE D'IMAGES DÉDIÉE ---
with onglet_analyse:
    st.subheader("Analyser une photo ou un document")
    fichier_image = st.file_uploader(
        "Choisissez une image (JPG, PNG, WEBP)",
        type=["jpg", "jpeg", "png", "webp"],
        key="uploader_analyse_dedie",
    )
    question_image = st.text_input(
        "Que voulez-vous savoir sur cette image ?",
        value="Décris et analyse cette image en détail en français.",
    )

    if fichier_image is not None:
        st.image(fichier_image, caption="Image importée", use_container_width=True)
        if st.button("🔍 Lancer l'analyse"):
            with st.spinner(f"{NOM_IA} analyse l'image..."):
                try:
                    limite_taille = 100000 if cle_pollinations else 13000
                    image_b64 = preparer_image_b64(fichier_image, max_chars=limite_taille)
                    analyse_texte = interroger_vision_pollinations(question_image, image_b64)
                    st.success("Analyse terminée :")
                    st.write(analyse_texte)

                    if activer_voix:
                        audio_analyse = generer_audio(analyse_texte, langue_voix)
                        st.audio(audio_analyse, format="audio/mp3", autoplay=True)
                except Exception as e:
                    st.error(f"Erreur analyse : {e}")

# --- ONGLET 3 : CRÉATION D'IMAGES ---
with onglet_creation:
    st.subheader(f"Générer une image avec {NOM_IA}")
    description_image = st.text_area(
        "Décrivez l'image que vous souhaitez créer :",
        placeholder="Ex : Un lion futuriste en armure dorée au coucher du soleil, style réaliste 4K",
    )

    if st.button("✨ Générer l'image"):
        if not description_image.strip():
            st.warning("Veuillez écrire une description d'abord.")
        else:
            with st.spinner(f"{NOM_IA} crée l'image..."):
                try:
                    prompt_encode = urllib.parse.quote(description_image)
                    url_pollinations = (
                        f"https://image.pollinations.ai/prompt/{prompt_encode}"
                        "?width=1024&height=1024&nologo=true"
                    )
                    headers = {}
                    if cle_pollinations:
                        headers["Authorization"] = f"Bearer {cle_pollinations}"

                    res = requests.get(url_pollinations, headers=headers, timeout=60)
                    if res.status_code == 200:
                        st.image(res.content, caption=description_image, use_container_width=True)
                        st.download_button(
                            label="⬇️ Télécharger l'image",
                            data=res.content,
                            file_name="eliemind_creation.png",
                            mime="image/png",
                        )
                        if activer_voix:
                            audio_creation = generer_audio(
                                "Voici l'image que j'ai créée pour vous.",
                                langue_voix,
                            )
                            st.audio(audio_creation, format="audio/mp3", autoplay=True)
                    else:
                        st.error(f"Erreur création image (code {res.status_code}).")
                except Exception as e:
                    st.error(f"Erreur création : {e}")
