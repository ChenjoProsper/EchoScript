
from unittest.mock import patch
import pytest

from app.services.deepgram_service import (
    transcribe_audio,
    DeepgramServiceError
)


def test_transcribe_audio_raises_error():
    with patch(
        "app.services.deepgram_service.get_deepgram_client"
    ) as mock_client:

        # Simuler une erreur lors de l'appel à Deepgram
        mock_client.return_value.listen.v1.media.transcribe_file.side_effect = (
            Exception("Deepgram API unavailable")
        )

        # Vérifier que notre exception personnalisée est levée
        with pytest.raises(DeepgramServiceError) as exc_info:
            transcribe_audio(b"fake audio data")

        assert str(exc_info.value) == "La transcription audio a échoué."


def test_transcribe_audio_returns_transcript():
    with patch(
        "app.services.deepgram_service.get_deepgram_client"
    ) as mock_client:

        mock_response = mock_client.return_value.listen.v1.media.transcribe_file

        mock_response.return_value.results.channels = [
            type("Channel", (), {
                "alternatives": [
                    type("Alternative", (), {
                        "transcript": "Bonjour, bienvenue sur EchoScript"
                    })()
                ]
            })()
        ]

        result = transcribe_audio(b"fake audio data")

        assert result == "Bonjour, bienvenue sur EchoScript"


def test_transcribe_audio_returns_empty_string():
    with patch(
        "app.services.deepgram_service.get_deepgram_client"
    ) as mock_client:

        mock_response = mock_client.return_value.listen.v1.media.transcribe_file

        mock_response.return_value.results.channels = []

        result = transcribe_audio(b"fake audio data")

        assert result == ""
