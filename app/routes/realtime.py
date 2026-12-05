
import asyncio

from deepgram import AsyncDeepgramClient
from deepgram.core.events import EventType
from deepgram.listen.v1.types import ListenV1Results
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from conf.settings import DEEPGRAM_API_KEY


router = APIRouter()

SUPPORTED_LANGUAGES = {"fr", "en"}


@router.websocket("/ws/audio")
async def audio_stream(websocket: WebSocket):
    await websocket.accept()

    language = websocket.query_params.get("language", "fr")

    if language not in SUPPORTED_LANGUAGES:
        await websocket.send_json({
            "type": "error",
            "message": "Langue non prise en charge."
        })
        await websocket.close()
        return

    if not DEEPGRAM_API_KEY:
        await websocket.send_json({
            "type": "error",
            "message": "La clé API Deepgram est absente."
        })
        await websocket.close()
        return

    client = AsyncDeepgramClient(api_key=DEEPGRAM_API_KEY)
    results_queue = asyncio.Queue()

    print(f"Connexion Deepgram : langue {language}")

    try:
        async with client.listen.v1.connect(
            model="nova-3",
            language=language,
            interim_results=True,
            smart_format=True,
            punctuate=True,
        ) as connection:

            def on_message(message):
                if isinstance(message, ListenV1Results):
                    if message.channel and message.channel.alternatives:
                        transcript = (
                            message.channel.alternatives[0].transcript
                        )

                        if transcript:
                            results_queue.put_nowait({
                                "type": "transcript",
                                "text": transcript,
                                "is_final": message.is_final,
                                "speech_final": message.speech_final,
                            })

            connection.on(EventType.MESSAGE, on_message)

            async def send_results_to_browser():
                while True:
                    result = await results_queue.get()
                    await websocket.send_json(result)

            listen_task = asyncio.create_task(
                connection.start_listening()
            )

            results_task = asyncio.create_task(
                send_results_to_browser()
            )

            try:
                while True:
                    audio_chunk = await websocket.receive_bytes()

                    await connection.send_media(audio_chunk)

            except WebSocketDisconnect:
                print("Navigateur déconnecté.")

            finally:
                # Demander à Deepgram de traiter les dernières données.
                await connection.send_finalize()

                await asyncio.sleep(1)

                await connection.send_close_stream()

                listen_task.cancel()
                results_task.cancel()

                await asyncio.gather(
                    listen_task,
                    results_task,
                    return_exceptions=True
                )

    except Exception as error:
        print(f"Erreur Deepgram Live : {error}")

        try:
            await websocket.send_json({
                "type": "error",
                "message": "Une erreur est survenue pendant la transcription."
            })
        except Exception:
            pass

    finally:
        print("Session de transcription terminée.")
