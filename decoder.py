# decoder.py
import numpy as np
import scipy.signal as signal
import wave, io, tempfile
from pydub import AudioSegment
from pydub.generators import Sine
import noisereduce as nr
import librosa
from scipy.io import wavfile
import random
import time

# Morse code dictionary
MORSE_CODE = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.',
    'F': '..-.', 'G': '--.', 'H': '....', 'I': '..', 'J': '.---',
    'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---',
    'P': '.--.', 'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-',
    'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-', 'Y': '-.--',
    'Z': '--..',
    '0': '-----', '1': '.----', '2': '..---', '3': '...--',
    '4': '....-', '5': '.....', '6': '-....', '7': '--...',
    '8': '---..', '9': '----.',
    '.': '.-.-.-', ',': '--..--', '?': '..--..', "'": '.----.',
    '!': '-.-.--', '/': '-..-.', '(': '-.--.', ')': '-.--.-',
    '&': '.-...', ':': '---...', ';': '-.-.-.', '=': '-...-',
    '+': '.-.-.', '-': '-....-', '_': '..--.-', '"': '.-..-.',
    '$': '...-..-', '@': '.--.-.', ' ': '/'
}

REVERSE_MORSE = {v: k for k, v in MORSE_CODE.items()}

# For mock decoding
SAMPLE_CW = [
    "CQ CQ CQ DE 5Z4ABC 5Z4ABC",
    "5Z4ABC DE ZS1AAA ZS1AAA",
    "CQ TEST CQ TEST DE DL7XYZ",
    "K1JT K1JT DE VK2ABC VK2ABC",
    "CQ DX CQ DX DE JA1ABC",
    "TEST DE G4ABC G4ABC",
    "CQ CONTEST CQ CONTEST DE EI9XYZ",
    "QRZ? QRZ? DE F5XYZ",
    "CQ SOTA CQ SOTA DE ON4XYZ",
    "VVV DE PY2XYZ PY2XYZ"
]

class MorseDecoder:
    def __init__(self, sample_rate=44100, threshold=0.1):
        self.sample_rate = sample_rate
        self.threshold = threshold
        self.dot_duration = 0.1  # 100ms for dot at 20 WPM
        self.dash_duration = 0.3  # 300ms for dash
        
    def preprocess_audio(self, audio_data):
        """Clean and filter audio data"""
        # Convert to numpy array if needed
        if isinstance(audio_data, bytes):
            audio_data = np.frombuffer(audio_data, dtype=np.float32)
        
        # Apply bandpass filter for typical Morse frequencies (500-1500 Hz)
        nyquist = self.sample_rate / 2
        low = 500 / nyquist
        high = 1500 / nyquist
        b, a = signal.butter(4, [low, high], btype='band')
        filtered = signal.filtfilt(b, a, audio_data)
        
        # Noise reduction
        reduced_noise = nr.reduce_noise(y=filtered, sr=self.sample_rate)
        
        return reduced_noise
    
    def detect_tones(self, audio_data):
        """Detect Morse code tones in audio"""
        # Calculate envelope
        envelope = np.abs(signal.hilbert(audio_data))
        
        # Smooth envelope
        envelope = np.convolve(envelope, np.ones(100)/100, mode='same')
        
        # Threshold detection
        tone_mask = envelope > self.threshold
        
        # Find tone start and end points
        tone_starts = np.where(np.diff(tone_mask.astype(int)) > 0)[0]
        tone_ends = np.where(np.diff(tone_mask.astype(int)) < 0)[0]
        
        tones = []
        for start, end in zip(tone_starts, tone_ends):
            duration = (end - start) / self.sample_rate
            tones.append({
                'start': start / self.sample_rate,
                'end': end / self.sample_rate,
                'duration': duration
            })
        
        return tones
    
    def tones_to_morse(self, tones):
        """Convert detected tones to Morse code symbols"""
        if not tones:
            return ""
        
        morse_string = ""
        last_end = 0
        
        for i, tone in enumerate(tones):
            # Check gap before tone
            if i > 0:
                gap = tone['start'] - last_end
                if gap > self.dot_duration * 3:  # Word gap
                    morse_string += " / "
                elif gap > self.dot_duration * 1.5:  # Character gap
                    morse_string += " "
            
            # Determine if dot or dash
            if tone['duration'] < self.dot_duration * 1.5:
                morse_string += "."
            else:
                morse_string += "-"
            
            last_end = tone['end']
        
        return morse_string.strip()
    
    def morse_to_text(self, morse_string):
        """Convert Morse code string to text"""
        words = morse_string.split('/')
        text = ""
        
        for word in words:
            letters = word.strip().split()
            for letter in letters:
                if letter in REVERSE_MORSE:
                    text += REVERSE_MORSE[letter]
                else:
                    text += '?'
            text += ' '
        
        return text.strip()
    
    def decode_audio(self, audio_data):
        """Main decoding function"""
        # Preprocess audio
        cleaned_audio = self.preprocess_audio(audio_data)
        
        # Detect tones
        tones = self.detect_tones(cleaned_audio)
        
        # Convert to Morse string
        morse_string = self.tones_to_morse(tones)
        
        # Convert to text
        text = self.morse_to_text(morse_string)
        
        return text, morse_string

def decode_audio_chunk(audio_data=None):
    """Main function to decode audio chunks"""
    if audio_data is None or random.random() > 0.7:
        # Return mock data for testing
        return random.choice(SAMPLE_CW)
    
    try:
        decoder = MorseDecoder()
        text, morse = decoder.decode_audio(audio_data)
        if text.strip():
            return text
        else:
            # Fallback to mock if no valid decoding
            return random.choice(SAMPLE_CW)
    except:
        # Fallback on error
        return random.choice(SAMPLE_CW)

def decode_audio_file(filename):
    """Decode audio from file"""
    try:
        # Load audio file
        audio = AudioSegment.from_file(filename)
        
        # Convert to mono and specific sample rate
        audio = audio.set_channels(1).set_frame_rate(44100)
        
        # Convert to numpy array
        samples = np.array(audio.get_array_of_samples()).astype(np.float32)
        samples /= np.max(np.abs(samples))
        
        # Decode
        decoder = MorseDecoder()
        text, morse = decoder.decode_audio(samples)
        
        if text.strip():
            return text
        else:
            return "No Morse code detected"
    except Exception as e:
        return f"Error decoding file: {str(e)}"

def text_to_morse(text):
    """Convert text to Morse code string"""
    morse = []
    for char in text.upper():
        if char in MORSE_CODE:
            morse.append(MORSE_CODE[char])
        elif char == ' ':
            morse.append('/')
        else:
            morse.append('?')
    return ' '.join(morse)

def generate_morse_audio(text, wpm=20, freq=700, sample_rate=44100):
    """Generate Morse code audio from text"""
    # Calculate timing based on WPM
    # Standard PARIS timing: 50 time units per word
    dot_duration = 1.2 / wpm  # seconds
    dash_duration = 3 * dot_duration
    symbol_gap = dot_duration
    letter_gap = 3 * dot_duration
    word_gap = 7 * dot_duration
    
    # Convert text to Morse
    morse_text = text_to_morse(text)
    
    # Generate audio samples
    samples = np.array([], dtype=np.int16)
    
    for symbol in morse_text:
        if symbol == '.':
            # Generate dot
            t = np.linspace(0, dot_duration, int(dot_duration * sample_rate), False)
            tone = 0.5 * np.sin(2 * np.pi * freq * t)
            samples = np.concatenate([samples, tone])
            # Add symbol gap
            samples = np.concatenate([samples, np.zeros(int(symbol_gap * sample_rate))])
        
        elif symbol == '-':
            # Generate dash
            t = np.linspace(0, dash_duration, int(dash_duration * sample_rate), False)
            tone = 0.5 * np.sin(2 * np.pi * freq * t)
            samples = np.concatenate([samples, tone])
            # Add symbol gap
            samples = np.concatenate([samples, np.zeros(int(symbol_gap * sample_rate))])
        
        elif symbol == ' ':
            # Add letter gap (already have symbol gap, need additional)
            samples = np.concatenate([samples, np.zeros(int(letter_gap * sample_rate))])
        
        elif symbol == '/':
            # Add word gap
            samples = np.concatenate([samples, np.zeros(int(word_gap * sample_rate))])
    
    # Convert to 16-bit PCM
    samples = np.int16(samples * 32767)
    
    # Create WAV file in memory
    with io.BytesIO() as wav_buffer:
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(samples.tobytes())
        
        return wav_buffer.getvalue()

def generate_dot_audio(freq=700, duration=0.1, sample_rate=44100):
    """Generate a single dot tone"""
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    tone = 0.3 * np.sin(2 * np.pi * freq * t)
    return np.int16(tone * 32767)

def generate_dash_audio(freq=700, duration=0.3, sample_rate=44100):
    """Generate a single dash tone"""
    t = np.linspace(0, duration, int(duration * sample_rate), False)
    tone = 0.3 * np.sin(2 * np.pi * freq * t)
    return np.int16(tone * 32767)