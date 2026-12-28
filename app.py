"""Coqui TTS as a local HTTP service for VB6 (or anything that can POST text)."""
import hmac, os, tempfile, threading, time

HOST = os.getenv("TTS_HOST", "127.0.0.1")
PORT = int(os.getenv("TTS_PORT", "5002"))
API_KEY = os.getenv("TTS_API_KEY", "")
if HOST != "127.0.0.1" and not API_KEY:
    raise SystemExit("Set TTS_API_KEY before listening on the network.")

import torch
from flask import Flask, Response, request
from TTS.api import TTS

MODEL = os.getenv("TTS_MODEL", "tts_models/en/ljspeech/tacotron2-DDC")
SQL_CONN = os.getenv("TTS_SQL_CONN", "")
MAX_CHARS = int(os.getenv("TTS_MAX_CHARS", "2000"))

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
tts = TTS(MODEL).to("cuda" if torch.cuda.is_available() else "cpu")
lock = threading.Lock()  # one synthesis at a time: the model is shared

PAGE = """<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Text to speech test</title>
<style>:root{color-scheme:light dark}body{font:16px/1.5 Verdana,sans-serif;max-width:36rem;margin:2rem auto;padding:0 1rem}
textarea,input,audio{width:100%;box-sizing:border-box;margin:.4rem 0;font:inherit}button{font:inherit;padding:.4rem 1.2rem}</style>
<h1>Text to speech test</h1>
<textarea id="t" rows="5" aria-label="Text to speak">Your order is ready.</textarea>
<input id="k" type="password" placeholder="API key (only if one is set)">
<button id="b">Speak</button><p id="m" role="status"></p><audio id="a" controls></audio>
<script>
b.onclick = async () => {
  b.disabled = true; m.textContent = "Creating audio...";
  try {
    const r = await fetch("/tts", {method: "POST", body: t.value, headers: {"X-API-Key": k.value}});
    if (!r.ok) throw new Error(await r.text());
    a.src = URL.createObjectURL(await r.blob()); m.textContent = ""; await a.play();
  } catch (e) { m.textContent = e.message; }
  b.disabled = false;
};
</script>"""


def log_to_sql(client, chars, ms, error):
    """Optional audit row. The spoken text itself is not stored."""
    if not SQL_CONN:
        return
    try:
        import pyodbc
        cn = pyodbc.connect(SQL_CONN, autocommit=True, timeout=3)
        try:
            cn.execute("INSERT INTO dbo.TtsLog (Client, Chars, DurationMs, Error) VALUES (?,?,?,?)",
                       client, chars, ms, error)
        finally:
            cn.close()
    except Exception:
        app.logger.exception("SQL logging failed")


@app.get("/")
def home():
    return PAGE


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL}


@app.post("/tts")
def synthesize():
    if API_KEY and not hmac.compare_digest(request.headers.get("X-API-Key", "").encode(), API_KEY.encode()):
        return "Wrong or missing API key.", 401
    text = request.get_data(as_text=True).strip()
    if not text or len(text) > MAX_CHARS:
        return f"Send 1 to {MAX_CHARS} characters of text.", 400

    options = {}
    if tts.is_multi_lingual:
        options["language"] = request.args.get("language", "en")
    if tts.is_multi_speaker:
        options["speaker"] = request.args.get("speaker") or tts.speakers[0]

    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    start, error = time.time(), None
    try:
        with lock:
            tts.tts_to_file(text=text, file_path=path, **options)
        with open(path, "rb") as f:
            return Response(f.read(), mimetype="audio/wav")
    except Exception as e:
        error = str(e)[:500]
        app.logger.exception("Synthesis failed")
        return "Synthesis failed: " + error, 500
    finally:
        os.remove(path)
        log_to_sql(request.remote_addr, len(text), int((time.time() - start) * 1000), error)


if __name__ == "__main__":
    from waitress import serve
    print(f"Ready on http://{HOST}:{PORT}")
    serve(app, host=HOST, port=PORT)
