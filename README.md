# TTS Windows

En Windows-app som läser upp text lokalt med Piper som standard, eller med Azure Speech SDK när premiumkvalitet väljs. Kör i bakgrunden som en systemtray-ikon och aktiveras via snabbtangenter eller högerklicksmenyn.



## Funktioner

- **Systemtray-ikon** — appen kör alltid i bakgrunden med en högerklicksmeny
- **Läs markerad text** — markera text var som helst och tryck på snabbtangenten
- **Screenshot OCR** — rita en ruta på skärmen, texten känns igen och läses upp
- **Textinmatningsfönster** — öppna med snabbtangent, klistra in eller skriv text manuellt och läs upp
- **Uppspelningsfönster** — visar texten och highlightar aktuellt ord i realtid
- **Hoppa i uppläsningen** — knapparna Föregående/Nästa stycke gör större hopp. För kortare hopp mellan meningar använder du Alt+vänsterpil och Alt+högerpil när uppspelningsfönstret har fokus. Klicka på ett ord för att fortsätta precis därifrån. Tomrader skiljer stycken; utan tomrader används radbrytningar. Hela texten och dess formatering finns kvar. Ett hopp förbereder ljudet från den nya positionen, vilket kan ge en väntan (och ny syntes hos Azure om den motorn används).
- **Markdown-stöd** — fetstil, kursiv, listor och citat renderas i uppspelningsfönstret
- **Förkortningsexpansion** — anpassningsbara förkortningar expanderas automatiskt vid uppläsning
- **Korta adresser** — webbadresser läses som ”länk finns” och e-postadresser som ”e-postadress finns”. Adressen står kvar och markeras i texten. I Inställningar kan du även välja att hoppa över adresser eller läsa dem i sin helhet.
- **Korta sökvägar** — fil- och nätverkssökvägar läses som ”sökväg finns” och står kvar i texten. Samma inställning gäller som för adresser. Sökvägar med blanksteg stöds i Windows-mappar och filnamn med filändelse; använd citattecken runt hela sökvägen när slutet annars är tvetydigt, exempelvis `"C:\Min mapp\En annan mapp"`.
- **Inställningsfönster** — byt röst, snabbtangenter och språk direkt i appen

| Uppspelningsfönster | Markdown-stöd | Inställningar |
|---|---|---|
| ![Huvudfönster](assets/screenshot-main.png) | ![Markdown](assets/screenshot-main_mark-down.png) | ![Inställningar](assets/screenshot-settings.png) |

## Ladda ner

Hämta senaste **TTS Windows.exe** från [Releases](https://github.com/wurf777/tts-windows/releases).

Lägg `config.py` bredvid exe-filen (kopiera från `config.example.py`). Piper är standard och kräver ingen API-nyckel. Azure-nyckeln behövs bara om Azure väljs som TTS-motor.

## Krav

- Windows 10/11
- Piper-modell för lokal uppläsning (följer med i byggda distributioner)
- Administratörsrättigheter (krävs för globala snabbtangenter)

*För att köra från källkod krävs även Python 3.10+ — se Installation nedan.*

## Installation

```bash
git clone https://github.com/wurf777/tts-windows.git
cd tts-windows
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Kopiera sedan konfigurationsfilen och fyll i dina uppgifter:

```bash
# Git Bash / macOS / Linux:
cp config.example.py config.py

# Windows cmd:
copy config.example.py config.py
```

Redigera `config.py` vid behov:

```python
TTS_PROVIDER = "piper"  # eller "azure"
PIPER_MODEL_PATH = "models/sv_SE-nst-medium.onnx"
AZURE_SPEECH_KEY = "din-nyckel-här"
AZURE_SPEECH_REGION = "swedencentral"
AZURE_VOICE_NAME = "sv-SE-MattiasNeural"
```

Ladda ned den svenska Piper-modellen med:

```bash
.venv\Scripts\python.exe -m piper.download_voices sv_SE-nst-medium --download-dir models
```

Inställningsfönstrets språk- och röstlistor byggs från de Piper-modeller som
finns lokalt i `models/`. Engelska stöds av Piper, men kräver att en engelsk
modell först laddas ned, till exempel:

```bash
.venv\Scripts\python.exe -m piper.download_voices en_US-lessac-medium --download-dir models
```

## Användning

Starta appen **som administratör** (krävs för globala snabbtangenter):

```bash
python main.py
```

Appen hamnar i systemtray-fältet. Högerklicka på ikonen för menyn.

### Snabbtangenter (standard)

| Tangent | Funktion |
|---|---|
| `Ctrl+Alt+S` | Läs markerad text |
| `Ctrl+Alt+O` | Screenshot OCR |
| `Ctrl+Alt+V` | Öppna textinmatning |

Snabbtangenterna kan ändras i `config.py` eller via inställningsfönstret i tray-menyn.

## Konfiguration

Alla inställningar finns i `config.py` (checkas inte in i git):

| Inställning | Beskrivning | Standardvärde |
|---|---|---|
| `TTS_PROVIDER` | TTS-motor: `piper` eller `azure` | `piper` |
| `PIPER_MODEL_PATH` | Sökväg till Piper-modellen | `models/sv_SE-nst-medium.onnx` |
| `AZURE_SPEECH_KEY` | Azure-nyckel | — |
| `AZURE_SPEECH_REGION` | Azure-region | `swedencentral` |
| `AZURE_VOICE_NAME` | Röst (Neural TTS) | `sv-SE-MattiasNeural` |
| `HOTKEY_READ_SELECTED` | Snabbtangent för text | `ctrl+alt+s` |
| `HOTKEY_SCREENSHOT_OCR` | Snabbtangent för OCR | `ctrl+alt+o` |
| `HOTKEY_OPEN_TEXT_INPUT` | Snabbtangent för textinmatningsfönster | `ctrl+alt+v` |
| `LANGUAGE` | Språk för OCR | `sv` |
| `ADDRESS_READING_MODE` | Adresser och sökvägar: `short` (kort ersättning), `skip` eller `read` | `short` |
| `CLIPBOARD_DELAY_MS` | Fördröjning efter Ctrl+C | `150` |

## Arkitektur

```
main.py              — entrypoint, tkinter mainloop, event-koordinator
tray.py              — systemtray-ikon (pystray, daemon-tråd)
hotkeys.py           — globala snabbtangenter (keyboard, daemon-tråd)
tts_engine.py        — Piper/Azure TTS och ordmarkeringshändelser
playback_window.py   — uppspelningsfönster med ord-highlighting
screenshot.py        — skärmdumpsöverlägg + Windows OCR (winrt)
settings_window.py   — inställningsfönster för röst, tangenter och språk
text_input_window.py — manuellt textinmatningsfönster
config_loader.py     — läser config.py dynamiskt från disk (stöd för exe och skript)
config.py            — lokal konfiguration (ignoreras av git)
config.example.py    — mall för config.py
```

### Trådmodell

- **Main thread** — tkinter mainloop + all UI
- **pystray-tråd** — tray-ikon (daemon)
- **keyboard-tråd** — globala snabbtangenter (daemon)
- **TTS-tråd** — Piper-syntes lokalt eller Azure-syntes per uppläsning (daemon)
- **OCR-tråd** — Windows OCR per screenshot (daemon)

TTS- och OCR-trådar kommunicerar med main thread via en `queue.Queue` som pollas var 50 ms.

## Beroenden

| Paket | Syfte |
|---|---|
| `azure-cognitiveservices-speech` | Azure Neural TTS + exakta word boundary-events |
| `piper-tts` | Lokal svensk neural TTS utan API-kostnad |
| `pystray` | Systemtray-ikon |
| `keyboard` | Globala snabbtangenter |
| `Pillow` | Bildhantering för screenshot |
| `pyperclip` | Clipboard-åtkomst |
| `winsdk` | Windows Runtime OCR |
| `numpy` | Bildkonvertering för OCR |
