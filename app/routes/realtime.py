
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

    listen_task = None
    results_task = None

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
                if not isinstance(message, ListenV1Results):
                    return

                if not message.channel or not message.channel.alternatives:
                    return

                transcript = message.channel.alternatives[0].transcript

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

                    if result is None:
                        break

                    try:
                        await websocket.send_json(result)
                    except (WebSocketDisconnect, RuntimeError):
                        break

            listen_task = asyncio.create_task(
                connection.start_listening()
            )

            results_task = asyncio.create_task(
                send_results_to_browser()
            )

            print("Connexion Deepgram établie. En attente du microphone...")

            try:
                while True:
                    receive_task = asyncio.create_task(
                        websocket.receive_bytes()
                    )

                    done, pending = await asyncio.wait(
                        {receive_task, listen_task},
                        return_when=asyncio.FIRST_COMPLETED
                    )

                    if listen_task in done:
                        receive_task.cancel()
                        await asyncio.gather(
                            receive_task,
                            return_exceptions=True
                        )

                        error = listen_task.exception()

                        if error:
                            raise error

                        print("La connexion Deepgram est terminée.")
                        break

                    audio_chunk = receive_task.result()

                    if not audio_chunk:
                        continue

                    # print(f"Audio reçu : {len(audio_chunk)} octets")

                    await connection.send_media(audio_chunk)

            except WebSocketDisconnect:
                print("Navigateur déconnecté.")

            finally:
                # Finaliser les dernières données audio.
                try:
                    await connection.send_finalize()
                    await asyncio.sleep(1)
                    await connection.send_close_stream()
                except Exception as error:
                    print(f"Erreur lors de la fermeture Deepgram : {error}")

                if listen_task and not listen_task.done():
                    try:
                        await asyncio.wait_for(listen_task, timeout=3)
                    except asyncio.TimeoutError:
                        listen_task.cancel()
                    except Exception as error:
                        print(f"Erreur écoute Deepgram : {error}")

                if listen_task and not listen_task.done():
                    listen_task.cancel()

                if listen_task:
                    await asyncio.gather(
                        listen_task,
                        return_exceptions=True
                    )

                # Arrêter proprement l'envoi des résultats.
                await results_queue.put(None)

                if results_task:
                    await asyncio.gather(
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
