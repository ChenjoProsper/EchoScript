from deepgram import DeepgramClient
from conf.settings import DEEPGRAM_API_KEY


class DeepgramServiceError(Exception):
    pass

def get_deepgram_client():
    return DeepgramClient(api_key=DEEPGRAM_API_KEY)


def transcribe_audio(audio_data: bytes) -> str:
    client = get_deepgram_client()

    try:
        response = client.listen.v1.media.transcribe_file(
            request=audio_data,
            model="nova-3",
            language="fr",
            smart_format=True,
            punctuate=True
        )
    except Exception as e:
        raise DeepgramServiceError("La transcription audio a échoué.") from e

    channels = response.results.channels  # type: ignore

    if not channels or not channels[0].alternatives:
        return ""

    return channels[0].alternatives[0].transcript # type: ignore