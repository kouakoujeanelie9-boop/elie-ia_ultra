import base64
import glob
import os
import random
import urllib.parse
import requests
import streamlit as st
from duckduckgo_search import DDGS
from groq import Groq
from pypdf import PdfReader

# Détection automatique de ton image logo quel que soit son nom
logos = [f for f in glob.glob("*.*") if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
fichier_logo = logos[0] if logos else None

st.set_page_config(page_title="NOVA-E - IA", page_icon=fichier_logo or "✨", layout="wide")

st.markdown("""
    <style>
    [data-testid="stToolbar"], #MainMenu, footer {visibility: hidden !important;}
    </style>
""", unsafe_allow_html=True)

client_texte = Groq(api_key=st.secrets["CLE_GROQ"])
mots_interdits = ["whisper", "guard", "orpheus", "tts", "playai", "distil", "vision"]
modeles_dispos = [m.id for m in client_texte.models.list().data if not any(w in m.id.lower() for w in mots_interdits)]

def demander_a_groq(messages):
    for m in modeles_dispos:
        try:
            return client_texte.chat.completions.create(model=m, messages=messages).choices[0].message.content
        except Exception:
            continue
    return "Erreur de connexion temporaire."

def transcrire_voix_whisper(audio_file):
    try:
        return client_texte.audio.transcriptions.create(file=("vocal.wav", audio_file.getvalue()), model="whisper-large-v3-turbo", language="fr").text
    except Exception:
        return ""

def generer_audio_fr(texte):
    try:
        q = urllib.parse.quote(texte.replace("*", "").replace("#", "")[:200])
        dom = "translate.google" + ".com"
        rep = requests.get(f"https://{dom}/translate_tts?ie=UTF-8&q={q}&tl=fr&client=tw-ob", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        if rep.status_code == 200:
            return rep.content
    except Exception:
        pass
    return None

def rechercher_sur_le_web(requete):
    try:
        with DDGS() as ddgs:
            res = list(ddgs.text(requete, region="fr-fr", max_results=4))
            return "\n\n[Infos Web] :\n" + "\n".join([f"- {r['title']} : {r['body']}" for r in res]) if res else ""
    except Exception:
        return ""

def analyser_image_envoyee(fichier_img, question):
    img_b64 = base64.b64encode(fichier_img.getvalue()).decode("utf-8")
    for mod in ["llama-3.2-90b-vision-preview", "llama-3.2-11b-vision-preview"]:
        try:
            rep = client_texte.chat.completions.create(
                model=mod,
                messages=[{"role": "user", "content": [{"type": "text", "text": f"Réponds en français : {question}"}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}]}]
            )
            return rep.choices[0].message.content
        except Exception:
            continue
    return "Serveur d'analyse photo occupé."

if fichier_logo:
    c1, c2 = st.columns([1, 8])
    c1.image(fichier_logo, width=70)
    c2.title("NOVA-E")
    c2.caption("Intelligence Artificielle créée par Elie")
else:
    st.title("✨ NOVA-E")
    st.caption("Intelligence Artificielle créée par Elie")

onglet_chat, onglet_image, onglet_voix = st.tabs(["💬 Discussion & Vocal", "🎨 Créer une Image", "🗣️ Faire parler NOVA-E"])

with onglet_chat:
    c1, c2 = st.columns([3, 1])
    recherche_web = c1.toggle("🌐 Recherche Internet en temps réel", value=True)
    if c2.button("🗑️ Nouvelle discussion"):
        st.session_state.messages = []
        st.session_state.dernier_audio = None
        st.rerun()

    fichier = st.file_uploader("Joindre un PDF, TXT ou une Photo :", type=["pdf", "txt", "jpg", "jpeg", "png"])
    doc_texte, est_photo = "", False
    if fichier:
        if fichier.type in ["image/jpeg", "image/png", "image/jpg"]:
            est_photo = True
            st.image(fichier, width=250)
        elif fichier.name.endswith(".pdf"):
            doc_texte = "\n".join([p.extract_text() for p in PdfReader(fichier).pages])[:12000]
            st.success("PDF chargé !")
        else:
            doc_texte = fichier.read().decode("utf-8", errors="ignore")[:12000]
            st.success("Fichier chargé !")

    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("dernier_audio", None)

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("audio"):
                st.audio(msg["audio"], format="audio/mp3")

    audio_enr = st.audio_input("🎙️ Parler au micro à NOVA-E")
    prompt_txt = st.chat_input("Écris ton message à NOVA-E...")
    prompt_final, est_vocal = None, False

    if audio_enr is not None and audio_enr != st.session_state.dernier_audio:
        st.session_state.dernier_audio = audio_enr
        with st.spinner("Écoute..."):
            txt = transcrire_voix_whisper(audio_enr)
            if txt:
                prompt_final, est_vocal = txt, True
            else:
                st.warning("Parle un peu plus près du micro.")
    elif prompt_txt:
        prompt_final = prompt_txt

    if prompt_final:
        st.session_state.messages.append({"role": "user", "content": prompt_final})
        st.chat_message("user").markdown(prompt_final)
        with st.chat_message("assistant"):
            if est_photo:
                with st.spinner("Analyse de la photo..."):
                    reponse = analyser_image_envoyee(fichier, prompt_final)
            else:
                with st.spinner("Réflexion..."):
                    ctx = f"\n\nDocument :\n{doc_texte}" if doc_texte else (rechercher_sur_le_web(prompt_final) if recherche_web else "")
                    msgs = [{"role": "system", "content": "Tu es NOVA-E, une IA avancée créée par Elie. Réponds toujours en français."}]
                    msgs += [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]]
                    msgs.append({"role": "user", "content": prompt_final + ctx})
                    reponse = demander_a_groq(msgs)
            st.markdown(reponse)
            audio_rep = generer_audio_fr(reponse) if est_vocal else None
            if audio_rep:
                st.audio(audio_rep, format="audio/mp3", autoplay=True)
        st.session_state.messages.append({"role": "assistant", "content": reponse, "audio": audio_rep})

with onglet_image:
    st.subheader("🎨 Studio Image NOVA-E (Vraie HD)")
    desc = st.text_input("Décris précisément l'image :")
    style = st.selectbox("Style :", ["Photo réaliste haute qualité", "Animation 3D style Pixar", "Illustration numérique", "Logo moderne professionnel"])
    if st.button("Générer l'image ✨") and desc:
        with st.spinner("Création HD..."):
            trad = demander_a_groq([{"role": "user", "content": f"Translate to literal English prompt only, no quotes: {desc} ({style})"}]) or desc
            q = urllib.parse.quote(trad.strip().strip('"'))
            seed = random.randint(1, 999999)
            img = None
            try:
                d1 = "gen.pollinations" + ".ai"
                r1 = requests.get(f"https://{d1}/image/{q}?model=flux&width=1024&height=1024&seed={seed}&nologo=true", headers={"Authorization": f"Bearer {st.secrets['CLE_POLLINATIONS']}"}, timeout=45)
                if r1.status_code == 200 and len(r1.content) > 5000:
                    img = r1.content
            except Exception:
                pass
            if not img:
                try:
                    d2 = "image.pollinations" + ".ai"
                    r2 = requests.get(f"https://{d2}/prompt/{q}?model=flux&width=1024&height=1024&seed={seed}&enhance=true&nologo=true", timeout=45)
                    if r2.status_code == 200 and len(r2.content) > 5000:
                        img = r2.content
                except Exception:
                    pass
            if img:
                st.image(img, caption=desc, width=600)
                st.download_button("⬇️ Télécharger l'image HD", data=img, file_name="novae_hd.jpg", mime="image/jpeg")
            else:
                st.error("Serveur image occupé, réessaie dans 10 secondes.")

with onglet_voix:
    st.subheader("🗣️ Studio Vocal NOVA-E")
    txt_v = st.text_area("Texte à lire à voix haute (max 200 caractères) :")
    if st.button("Générer la voix 🔊") and txt_v:
        with st.spinner("Création de la voix..."):
            aud = generer_audio_fr(txt_v)
            st.audio(aud, format="audio/mp3") if aud else st.error("Erreur audio temporaire.")
