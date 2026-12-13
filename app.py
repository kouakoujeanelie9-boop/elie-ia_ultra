import os
import uuid
import base64
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from openai import OpenAI
from gtts import gTTS

app = FastAPI(title="NOVA‑E")

# Client OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---------------------------------------------------------
# 1. ANALYSE D’IMAGE
# ---------------------------------------------------------
@app.post("/analyze-image")
async def analyze_image(file: UploadFile = File(...)):
    image_bytes = await file.read()

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Tu es NOVA‑E, une IA experte en analyse d’images."},
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": "Analyse cette image."},
                    {"type": "input_image", "image": image_bytes}
                ]
            }
        ]
    )

    analysis = response.choices[0].message["content"]
    return {"analysis": analysis}


# ---------------------------------------------------------
# 2. GÉNÉRATION D’IMAGE
# ---------------------------------------------------------
@app.post("/generate-image")
async def generate_image(prompt: str):
    result = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024"
    )

    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)

    image_path = f"generated_{uuid.uuid4()}.png"
    with open(image_path, "wb") as f:
        f.write(image_bytes)

    return FileResponse(image_path)


# ---------------------------------------------------------
# 3. RÉPONSE VOCALE (TTS)
# ---------------------------------------------------------
@app.post("/talk")
async def talk_to_nova(text: str):
    # Réponse textuelle de NOVA‑E
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Tu es NOVA‑E, une IA qui parle avec une voix douce et naturelle."},
            {"role": "user", "content": text}
        ]
    )

    nova_reply = response.choices[0].message["content"]

    # Génération audio
    os.makedirs("audio", exist_ok=True)
    audio_path = f"audio/nova_voice_{uuid.uuid4()}.mp3"

    tts = gTTS(nova_reply, lang="fr")
    tts.save(audio_path)

    return {
        "text": nova_reply,
        "audio_file": audio_path
    }
