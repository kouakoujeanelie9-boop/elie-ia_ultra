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
                            break  # Succès : on arrête la boucle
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
