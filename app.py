import re

def nettoyer_pour_voix(texte: str) -> str:
    # Supprime les blocs de code ```...```
    texte = re.sub(r"```.*?```", " ", texte, flags=re.DOTALL)
    # Supprime les liens Markdown [texte](url) -> garde uniquement le texte
    texte = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", texte)
    # Supprime les astérisques (*, **, ***), dièses (#), tildes (~) et backticks (`)
    texte = re.sub(r"[*#~`]+", "", texte)
    # Nettoie les espaces multiples et sauts de ligne excessifs
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte

# Fonction pour générer l'audio (Text-to-Speech) sans lire les symboles Markdown
def generer_audio(texte: str, lang: str = "fr") -> io.BytesIO:
    texte_propre = nettoyer_pour_voix(texte)
    if not texte_propre:
        texte_propre = texte
    tts = gTTS(text=texte_propre, lang=lang)
    audio_fp = io.BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    return audio_fp
