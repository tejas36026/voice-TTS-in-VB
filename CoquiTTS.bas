Attribute VB_Name = "CoquiTTS"
Option Explicit

Private Declare Function PlaySound Lib "winmm.dll" Alias "PlaySoundA" _
    (ByVal lpszName As String, ByVal hModule As Long, ByVal dwFlags As Long) As Long

Private Const TTS_URL As String = "http://127.0.0.1:5002/tts"
Private Const TTS_KEY As String = ""   ' must match TTS_API_KEY on the server

' One line from anywhere:   Speak "Your order is ready"
Public Sub Speak(ByVal Text As String)
    Dim wav As String
    wav = Environ$("TEMP") & "\coqui_tts.wav"
    PlaySound vbNullString, 0, 0        ' stop and release the previous file
    TextToWav Text, wav
    PlaySound wav, 0, &H20003           ' from file, async, no default beep
End Sub

' Save speech to a file. Query example: "?language=fr&speaker=Name%20Here"
Public Sub TextToWav(ByVal Text As String, ByVal WavPath As String, _
                     Optional ByVal Query As String = "")
    Dim http As Object, stm As Object
    Set http = CreateObject("MSXML2.ServerXMLHTTP.6.0")
    http.setTimeouts 5000, 5000, 30000, 180000
    http.Open "POST", TTS_URL & Query, False
    http.setRequestHeader "Content-Type", "text/plain; charset=utf-8"
    If Len(TTS_KEY) > 0 Then http.setRequestHeader "X-API-Key", TTS_KEY
    http.send Text                      ' MSXML sends VB strings as UTF-8
    If http.Status <> 200 Then
        Err.Raise vbObjectError + 513, "CoquiTTS", http.Status & ": " & http.responseText
    End If

    Set stm = CreateObject("ADODB.Stream")
    stm.Type = 1                        ' binary
    stm.Open
    stm.Write http.responseBody
    stm.SaveToFile WavPath, 2           ' overwrite
    stm.Close
End Sub
