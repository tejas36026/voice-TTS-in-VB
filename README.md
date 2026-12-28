# Text to speech for VB6

## Start the service
1. Install 64-bit Python 3.12.
2. Double-click `run.bat`. The first run needs internet to download packages and the voice model.
3. Test it at http://127.0.0.1:5002

## Use it from VB6
Add `CoquiTTS.bas` (Project > Add Module > Existing), then:

    Speak "Your order is ready"
    TextToWav "Hello", "C:\Temp\hello.wav"
    Speak rs!Message & ""        ' text from a SQL Server recordset

Calls wait until the audio is created. Use `On Error` to handle a stopped service.

## Settings (environment variables, set before starting)
- `TTS_MODEL`: another Coqui model name.
- `TTS_HOST=0.0.0.0` and `TTS_API_KEY`: share one server across the LAN. Change `TTS_URL` and `TTS_KEY` in the module. Traffic is plain HTTP, so use a trusted network only.
- `TTS_SQL_CONN`: turn on logging (run `schema.sql` first). Example:
  `Driver={ODBC Driver 18 for SQL Server};Server=.;Database=YourDb;Trusted_Connection=yes;TrustServerCertificate=yes`
- `TTS_MAX_CHARS`: longest text accepted (default 2000).

## Before production
- Check the license of the model you use. XTTS v2 is limited to non-commercial use.
- The original coqui-ai/TTS repository is no longer maintained; this uses the maintained `coqui-tts` package.
