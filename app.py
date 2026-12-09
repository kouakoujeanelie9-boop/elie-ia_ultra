import base64
import random
import urllib.parse
import requests
import streamlit as st
from duckduckgo_search import DDGS
from groq import Groq
from pypdf import PdfReader

st.set_page_config(page_title="ELIE IA ULTRA", page_icon="🚀", layout="centered")

# Design sombre style ChatGPT + Masquage barre GitHub
st.markdown("""
    <style>
    .stApp {
        background-color: #212121;
        color: #ECECEC;
    }
    [data-testid="stToolbar"], #MainMenu, footer {
        visibility: hidden !important;
    }
    [data-testid="stChatMessage"] {
        background-color: #2F2F2F;
        border-radius: 16px;
        padding: 14px 18px;
        margin-bottom: 10px;
    }
    .stChatInputContainer {
        background-color: #2F2F2F !important;
        border-radius: 24px !important;
    }
    h1, h2, h3, p, label {
        color: #ECECEC !important;
    }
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
    return "Erreur de connexion temporaire, réessaie."

def rechercher_sur_le_web(requete):
    try:
        with DDGS() as ddgs:
            resultats = list(ddgs.text(requete, region="fr-fr", max_results=4))
            if not resultats:
                return ""
            resume = "\n".join([f"- {r['title']} : {r['body']}" for r in resultats])
            return f"\n\n[Infos trouvées sur Internet en temps réel] :\n{resume}"
    except Exception:
        return ""

def generer_image_hd(description):
    consigne = (
        "Translate this image description into a clear, detailed English prompt. "
        "Output ONLY the English prompt, no quotes: " + description
    )
    trad = demander_a_groq([{"role": "user", "content": consigne}]) or description
    trad = trad.strip().strip('"')
    prompt_encode = urllib.parse.quote(trad)
    graine = random.randint(1, 999999)
    domaine_hd = "gen.pollinations" + ".ai"
    url_image = f"https://{domaine_hd}/image/{prompt_encode}?model=flux&width=1024&height=1024&seed={graine}&nologo=true"
    headers = {"Authorization": f"Bearer {st.secrets['CLE_POLLINATIONS']}"}
    rep = requests.get(url_image, headers=headers, timeout=60)
    if rep.status_code == 200:
        return rep.content
    return None

def analyser_image_envoyee(fichier_img, question):
    img_b64 = base64.b64encode(fichier_img.read()).decode("utf-8")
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

# En-tête épuré style ChatGPT
col_titre, col_reset = st.columns([4, 1])
with col_titre:
    st.markdown("### 🚀 ELIE IA ULTRA")
with col_reset:
    if st.button("➕ Nouveau"):
        st.session_state.messages = []
        st.rerun()

# Barre d'options discrète juste au-dessus du chat
with st.expander("📎 Joindre un fichier (PDF, TXT, Photo) ou activer le Web"):
    recherche_web = st.toggle("🌐 Recherche Internet en temps réel", value=True)
    fichier = st.file_uploader("Envoyer un PDF, un texte ou une photo à analyser :", type=["pdf", "txt", "jpg", "jpeg", "png"])

if "messages" not in st.session_state:
    st.session_state.messages = []

if not st.session_state.messages:
    st.markdown("<div style='text-align:center; padding: 40px 10px; color: #9B9B9B;'><h2>Comment puis-je t'aider aujourd'hui ?</h2><p>Demande-moi n'importe quoi, envoie un PDF/une photo ou dis « Dessine... » pour créer une image HD.</p></div>", unsafe_allow_html=True)

# Affichage de l'historique style ChatGPT
for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "🚀"):
        if "image" in msg:
            st.image(msg["image"], width=500)
            st.download_button("⬇️ Télécharger l'image HD", data=msg["image"], file_name=f"elie_ia_{idx}.jpg", mime="image/jpeg", key=f"dl_{idx}")
        else:
            st.markdown(msg["content"])

# Barre de discussion unique en bas
if prompt := st.chat_input("Envoyer un message à ELIE IA ULTRA..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)

    mots_image = ["dessine", "génère une image", "genere une image", "crée une image", "cree une image", "fais une image", "photo de", "illustration de"]
    est_demande_image = any(mot in prompt.lower() for mot in mots_image)

    with st.chat_message("assistant", avatar="🚀"):
        # Cas 1 : Création d'image automatique dans le chat
        if est_demande_image:
            with st.spinner("Création de l'image HD en cours..."):
                img_bytes = generer_image_hd(prompt)
                if img_bytes:
                    st.image(img_bytes, width=500)
                    st.download_button("⬇️ Télécharger l'image HD", data=img_bytes, file_name="elie_ia_hd.jpg", mime="image/jpeg")
                    st.session_state.messages.append({"role": "assistant", "content": "Image générée", "image": img_bytes})
                else:
                    err = "Impossible de générer l'image pour le moment, réessaie dans quelques secondes."
                    st.error(err)
                    st.session_state.messages.append({"role": "assistant", "content": err})

        # Cas 2 : Analyse d'une photo envoyée
        elif fichier and fichier.type in ["image/jpeg", "image/png", "image/jpg"]:
            with st.spinner("Analyse de la photo..."):
                reponse = analyser_image_envoyee(fichier, prompt)
                st.markdown(reponse)
                st.session_state.messages.append({"role": "assistant", "content": reponse})

        # Cas 3 : Discussion intelligente + PDF + Recherche Web en direct
        else:
            with st.spinner("Réflexion en cours..."):
                contexte_sup = ""
                if fichier:
                    if fichier.name.endswith(".pdf"):
                        lecteur = PdfReader(fichier)
                        contexte_sup += "\n\n[Contenu du PDF] :\n" + "\n".join([p.extract_text() for p in lecteur.pages])[:12000]
                    else:
                        contexte_sup += "\n\n[Contenu du fichier] :\n" + fichier.read().decode("utf-8", errors="ignore")[:12000]
                elif recherche_web:
                    contexte_sup += rechercher_sur_le_web(prompt)

                messages_envoi = [{
                    "role": "system",
                    "content": (
                        "Tu es ELIE IA ULTRA, une intelligence artificielle de pointe créée par Elie. "
                        "Réponds toujours en français de manière claire, structurée et complète, comme ChatGPT. "
                        "Si des informations Internet récentes sont fournies, utilise-les pour donner une réponse à jour."
                    )
                }]
                for m in st.session_state.messages[:-1]:
                    if "image" not in m:
                        messages_envoi.append({"role": m["role"], "content": m["content"]})
                messages_envoi.append({"role": "user", "content": prompt + contexte_sup})

                reponse = demander_a_groq(messages_envoi)
                st.markdown(reponse)
                st.session_state.messages.append({"role": "assistant", "content": reponse})
