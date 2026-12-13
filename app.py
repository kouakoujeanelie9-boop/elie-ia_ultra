from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from openai import OpenAI
from gtts import gTTS
import uuid
import os

app = FastAPI(title="NOVA‑E")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# --- Analyse d'image ---
@app.post("/analyze-image")
async def analyze_image(file: UploadFile = File(...)):
    image_bytes = await file.read()

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Tu es NOVA‑E, une IA experte en analyse d’images."},
            {"role": "user", "content": "Analyse cette image."}
        ],
        files=[{"name": file.filename, "mime_type": file.content_type, "data": image_bytes}]
    )

    return {"analysis": response.choices[0].message["content"]}

# --- Génération d'image ---
@app.post("/generate-image")
async def generate_image(prompt: str):
    result = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024"
    )

    image_base64 = result.data[0].b64_json
    image_path = f"generated_{uuid.uuid4()}.png"

    with open(image_path, "wb") as f:
        f.write(base64.b64decode(image_base64))

    return FileResponse(image_path)

# --- Réponse vocale ---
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
    audio_path = f"nova_voice_{uuid.uuid4()}.mp3"
    tts = gTTS(nova_reply, lang="fr")
    tts.save(audio_path)

    return {
        "text": nova_reply,
        "audio_file": audio_path
    }
