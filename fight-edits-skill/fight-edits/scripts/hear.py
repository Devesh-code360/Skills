"""hear.py <16 kHz wav> <model> <model folder> [hint]: word timings as JSON. Its own process, because OpenCV and PyAV ship clashing libraries."""
import json, sys
import soundfile as sf
from faster_whisper import WhisperModel
x, _ = sf.read(sys.argv[1], dtype='float32')      # samples, not a path: newer PyAV versions break transcribe(<path>)
md = WhisperModel(sys.argv[2], device='cpu', compute_type='int8', download_root=sys.argv[3])
seg, _ = md.transcribe(x, word_timestamps=True, beam_size=5, initial_prompt=sys.argv[4] or None)
print(json.dumps([[w.word.strip(), float(w.start), float(w.end)] for s in seg for w in s.words if w.word.strip()]))
