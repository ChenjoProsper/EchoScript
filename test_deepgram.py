from app.services.deepgram_service import transcribe_audio

result = transcribe_audio("test_audio.m4a")

print(result)