from deepgram import DeepgramClient
from conf.settings import DEEPGRAM_API_KEY


def get_deepgram_client():
    return DeepgramClient(api_key=DEEPGRAM_API_KEY)

def transcribe_audio(file_path: str):
    client = get_deepgram_client()

    with open(file_path, "rb") as audio_file:
        response = client.listen.v1.media.transcribe_file(
            request=audio_file,
            model="nova-3",
            language="fr",
            smart_format=True
        )
    transcript = (
        response.results.channels[0].alternatives[0].transcript # type: ignore
    )

    return transcript