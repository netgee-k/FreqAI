# app.py - COMPLETE FIXED VERSION
import sys
import os
import traceback

# ========== FIX FOR PYDUBS PYAUDIOOP ISSUE ==========
# Try to create pyaudioop alias before pydub imports it
try:
    import audioop
    sys.modules['pyaudioop'] = audioop
    print("✅ Created pyaudioop alias for pydub")
except ImportError as e:
    print(f"⚠️  Could not import audioop: {e}")

# Now import pydub
try:
    from pydub import AudioSegment
    from pydub.generators import Sine
    PYDUB_AVAILABLE = True
    print("✅ Successfully imported pydub")
except ImportError as e:
    print(f"⚠️  pydub import failed: {e}")
    PYDUB_AVAILABLE = False
    # Create minimal fallbacks
    class AudioSegment:
        @staticmethod
        def from_file(filename):
            class MockAudio:
                def set_channels(self, n): return self
                def set_frame_rate(self, rate): return self
                def get_array_of_samples(self):
                    import numpy as np
                    return np.zeros(44100, dtype=np.int16)
            return MockAudio()
    class Sine:
        def __init__(self, freq): self.freq = freq

# Try to import pyaudiowpatch for audio playback
try:
    import pyaudiowpatch as pyaudio
    PYAUDIO_AVAILABLE = True
    print("✅ Successfully imported pyaudiowpatch")
except ImportError as e:
    print(f"⚠️  pyaudiowpatch import failed: {e}")
    PYAUDIO_AVAILABLE = False
    pyaudio = None

# Try sounddevice for recording
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
    print("✅ Successfully imported sounddevice")
except ImportError as e:
    print(f"⚠️  sounddevice import failed: {e}")
    SOUNDDEVICE_AVAILABLE = False
    sd = None

# Continue with other imports
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
import json, time, asyncio, wave, io, numpy as np
import queue, threading
from decoder import decode_audio_chunk, decode_audio_file, generate_morse_audio
from callsign import extract_callsign, generate_cw_message
from logger import log_callsign, get_logs

# ========== FASTAPI APP ==========
app = FastAPI(title="Morse Code System")

# Serve frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")

# Audio processing queue
audio_queue = queue.Queue()
is_recording = False
sample_rate = 44100
channels = 1

class ConnectionManager:
    def __init__(self):
        self.active_connections = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def home():
    return FileResponse("frontend/index.html")

@app.get("/api/status")
async def get_status():
    """Get system status"""
    return {
        "status": "running",
        "pydub_available": PYDUB_AVAILABLE,
        "pyaudio_available": PYAUDIO_AVAILABLE,
        "sounddevice_available": SOUNDDEVICE_AVAILABLE,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }

@app.get("/api/audio/devices")
async def get_audio_devices():
    """Get available audio input devices"""
    if not SOUNDDEVICE_AVAILABLE:
        return {"devices": [], "warning": "sounddevice not available"}
    
    try:
        devices = sd.query_devices()
        input_devices = [
            {"id": i, "name": d['name'], "max_input_channels": d['max_input_channels']}
            for i, d in enumerate(devices) if d['max_input_channels'] > 0
        ]
        return {"devices": input_devices}
    except Exception as e:
        return {"devices": [], "error": str(e)}

@app.post("/api/audio/record/start")
async def start_audio_recording(device_id: int = 0, duration: float = 10.0):
    """Start recording audio from specified device"""
    global is_recording
    
    if not SOUNDDEVICE_AVAILABLE:
        return {"status": "error", "message": "sounddevice not available"}
    
    def audio_callback(indata, frames, time, status):
        if status:
            print(f"Audio callback status: {status}")
        if is_recording:
            audio_data = {
                "raw_audio": indata.tobytes(),
                "sampling_rate": sample_rate,
                "timestamp": time.currentTime
            }
            audio_queue.put(audio_data)
    
    if not is_recording:
        is_recording = True
        stream = sd.InputStream(
            device=device_id,
            channels=channels,
            samplerate=sample_rate,
            callback=audio_callback
        )
        stream.start()
        
        def process_audio():
            while is_recording:
                try:
                    audio_data = audio_queue.get(timeout=0.1)
                    decoded = decode_audio_chunk(np.frombuffer(audio_data["raw_audio"], dtype=np.float32))
                    if decoded and len(decoded.strip()) > 0:
                        callsign_info = extract_callsign(decoded)
                        message = {
                            "type": "decode_update",
                            "decoded": decoded,
                            "callsign": callsign_info["callsign"],
                            "country": callsign_info["country"],
                            "prefix": callsign_info["prefix"],
                            "confidence": 0.93,
                            "timestamp": time.strftime("%H:%M:%S"),
                            "source": "microphone"
                        }
                        asyncio.run_coroutine_threadsafe(
                            manager.broadcast(message), 
                            asyncio.get_event_loop()
                        )
                except queue.Empty:
                    continue
        
        threading.Thread(target=process_audio, daemon=True).start()
        
        return {"status": "recording_started", "device_id": device_id, "duration": duration}
    return {"status": "already_recording"}

@app.post("/api/audio/record/stop")
async def stop_audio_recording():
    """Stop recording audio"""
    global is_recording
    is_recording = False
    return {"status": "recording_stopped"}

@app.post("/api/audio/upload")
async def upload_audio_file(file: UploadFile = File(...)):
    """Upload and decode audio file"""
    if not PYDUB_AVAILABLE:
        return {
            "filename": file.filename,
            "decoded": "Audio processing not available (pydub missing)",
            "callsign": None,
            "country": "Unknown",
            "prefix": None
        }
    
    contents = await file.read()
    
    # Save to temporary file
    temp_filename = f"temp_{int(time.time())}_{file.filename}"
    with open(temp_filename, "wb") as f:
        f.write(contents)
    
    # Decode the audio file
    decoded_text = decode_audio_file(temp_filename)
    callsign_info = extract_callsign(decoded_text)
    
    # Clean up temp file
    try:
        os.remove(temp_filename)
    except:
        pass
    
    return {
        "filename": file.filename,
        "decoded": decoded_text,
        "callsign": callsign_info["callsign"],
        "country": callsign_info["country"],
        "prefix": callsign_info["prefix"]
    }

@app.post("/api/morse/generate")
async def generate_morse(text: str, wpm: int = 20, freq: int = 700):
    """Generate Morse code audio for given text"""
    audio_data = generate_morse_audio(text, wpm=wpm, freq=freq)
    
    # Save audio file
    filename = f"morse_{int(time.time())}.wav"
    try:
        with wave.open(filename, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(44100)
            wav_file.writeframes(audio_data)
        
        audio_url = f"/static/{filename}"
    except Exception as e:
        audio_url = f"error: {str(e)}"
    
    return {
        "filename": filename,
        "text": text,
        "wpm": wpm,
        "frequency": freq,
        "morse": text_to_morse(text),
        "audio_url": audio_url,
        "size_bytes": len(audio_data)
    }

def play_audio_with_pyaudio(audio_data):
    """Play audio using pyaudiowpatch"""
    if not PYAUDIO_AVAILABLE or pyaudio is None:
        return False, "pyaudiowpatch not available"
    
    try:
        # Create PyAudio instance
        p = pyaudio.PyAudio()
        
        # Open stream
        stream = p.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=44100,
            output=True
        )
        
        # Play audio
        stream.write(audio_data)
        
        # Close stream
        stream.stop_stream()
        stream.close()
        p.terminate()
        
        return True, "played successfully"
    except Exception as e:
        return False, str(e)

@app.post("/api/morse/transmit")
async def transmit_morse(text: str, wpm: int = 20, freq: int = 700):
    """Transmit Morse code via sound output"""
    audio_data = generate_morse_audio(text, wpm=wpm, freq=freq)
    
    # Try to play audio using pyaudiowpatch
    success, message = play_audio_with_pyaudio(audio_data)
    
    # Log transmission
    callsign_info = extract_callsign(text)
    if callsign_info["callsign"]:
        log_callsign(callsign_info["callsign"], f"{freq}Hz", text=text)
    
    return {
        "status": "transmitted" if success else "failed",
        "text": text,
        "wpm": wpm,
        "frequency": freq,
        "playback": {
            "success": success,
            "message": message,
            "engine": "pyaudiowpatch" if PYAUDIO_AVAILABLE else "none"
        },
        "callsign": callsign_info["callsign"],
        "country": callsign_info["country"],
        "duration": len(audio_data) / 17640
    }

@app.get("/api/logs")
async def get_transmission_logs(limit: int = 100):
    """Get transmission logs"""
    return {"logs": get_logs()[:limit]}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    
    try:
        # Send welcome message
        await manager.send_personal_message({
            "type": "connection",
            "message": "Connected to Morse Code System",
            "timestamp": time.strftime("%H:%M:%S")
        }, websocket)
        
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                message = json.loads(data)
                
                if message["type"] == "keypress":
                    key = message.get("key", "")
                    if key.upper() in ".- " or key == "Backspace" or key == "Enter":
                        # Generate tone for dot/dash
                        if key == ".":
                            # Generate dot tone
                            dot_audio = generate_morse_audio(
                                ".", 
                                wpm=message.get("wpm", 20), 
                                freq=message.get("freq", 700)
                            )
                            success, _ = play_audio_with_pyaudio(dot_audio)
                            
                            await manager.send_personal_message({
                                "type": "audio_tone",
                                "tone": "dot",
                                "duration": 100,
                                "played": success
                            }, websocket)
                            
                        elif key == "-":
                            # Generate dash tone
                            dash_audio = generate_morse_audio(
                                "-", 
                                wpm=message.get("wpm", 20), 
                                freq=message.get("freq", 700)
                            )
                            success, _ = play_audio_with_pyaudio(dash_audio)
                            
                            await manager.send_personal_message({
                                "type": "audio_tone",
                                "tone": "dash",
                                "duration": 300,
                                "played": success
                            }, websocket)
                        
                        # Broadcast typing to all clients
                        await manager.broadcast({
                            "type": "typing_update",
                            "key": key,
                            "timestamp": time.strftime("%H:%M:%S"),
                            "client_id": id(websocket)
                        })
                
                elif message["type"] == "decode_request":
                    text = message.get("text", "")
                    callsign_info = extract_callsign(text)
                    
                    await manager.send_personal_message({
                        "type": "decode_result",
                        "decoded": text,
                        "callsign": callsign_info["callsign"],
                        "country": callsign_info["country"],
                        "confidence": callsign_info["confidence"],
                        "timestamp": time.strftime("%H:%M:%S")
                    }, websocket)
                
                elif message["type"] == "transmit_request":
                    text = message.get("text", "")
                    wpm = message.get("wpm", 20)
                    freq = message.get("freq", 700)
                    
                    if text.strip():
                        # Generate Morse audio
                        audio_data = generate_morse_audio(text, wpm=wpm, freq=freq)
                        
                        # Start transmission
                        await manager.send_personal_message({
                            "type": "transmit_start",
                            "text": text,
                            "duration": len(audio_data) / 17640
                        }, websocket)
                        
                        # Play the audio
                        success, play_message = play_audio_with_pyaudio(audio_data)
                        
                        # Log transmission
                        callsign_info = extract_callsign(text)
                        if callsign_info["callsign"]:
                            log_callsign(callsign_info["callsign"], f"{freq}Hz", text=text)
                        
                        # Wait for transmission to complete
                        await asyncio.sleep(len(audio_data) / 17640)
                        
                        await manager.send_personal_message({
                            "type": "transmit_complete",
                            "text": text,
                            "success": success,
                            "message": play_message
                        }, websocket)
                
                elif message["type"] == "typing":
                    # Broadcast typing to other clients
                    await manager.broadcast({
                        "type": "typing_update",
                        "text": message.get("text", ""),
                        "timestamp": time.strftime("%H:%M:%S")
                    })
                    
            except asyncio.TimeoutError:
                # No message from client, send periodic updates
                pass
            
            # Send periodic mock decoding updates (for demo)
            import random
            if random.random() < 0.05:  # 5% chance each loop
                decoded = decode_audio_chunk(None)
                callsign_info = extract_callsign(decoded)
                
                await manager.broadcast({
                    "type": "decode_update",
                    "decoded": decoded,
                    "callsign": callsign_info["callsign"],
                    "country": callsign_info["country"],
                    "confidence": callsign_info["confidence"],
                    "freq": random.choice(["7.040", "14.070", "21.140", "28.080"]) + " MHz",
                    "timestamp": time.strftime("%H:%M:%S")
                })
            
            await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        traceback.print_exc()
        manager.disconnect(websocket)

# Helper function for text to morse conversion
def text_to_morse(text):
    """Convert text to Morse code string"""
    from decoder import text_to_morse as decoder_text_to_morse
    return decoder_text_to_morse(text)

if __name__ == "__main__":
    print(f"""
    ============================================
    Morse Code System
    ============================================
    Audio Processing (pydub): {'✅' if PYDUB_AVAILABLE else '❌'}
    Audio Playback (pyaudiowpatch): {'✅' if PYAUDIO_AVAILABLE else '❌'}
    Audio Recording (sounddevice): {'✅' if SOUNDDEVICE_AVAILABLE else '❌'}
    ============================================
    Starting server on http://0.0.0.0:8000
    ============================================
    """)
    
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")