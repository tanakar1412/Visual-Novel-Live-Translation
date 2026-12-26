# VN Live Translator

Translates Japanese text in visual novels to English. It reads a region of your screen with MeikiOCR and translates it with Sugoi v4, running on the CPU.

## Requirements

- Windows, 64-bit
- Python 3.13 (Python 3.15 does not work yet, because `onnxruntime` has no release for it)
- Internet for the first run, to download the models (the translation model is about 1.1 GB)
- No graphics card, Tesseract or Ollama needed

## Install

```
py -3.13 -m pip install meikiocr deep-translator pillow numpy ctranslate2 sentencepiece huggingface_hub
```

Warnings about folders "not on PATH" are harmless.

## Run

```
cd D:\hoc
py -3.13 vn_translator_fast.py
```

In VS Code, press `Ctrl+Shift+P`, choose **Python: Select Interpreter** and pick 3.13 before using the Run button.

## Use

1. Start your game in windowed or borderless mode.
2. Wait until the translator window says **Ready**.
3. Click **Select Region** and drag a box around the dialogue text. Press `Esc` to cancel.
4. Play. The translation updates when the text changes.

Select the region again if you move or resize the game window.

## Settings

Edit these near the top of `vn_translator_fast.py`.

| Setting | Default | What it does |
|---|---|---|
| `TRANSLATOR` | `"offline"` | `"offline"` uses Sugoi v4. `"google"` is lighter but needs internet and sends the text to Google. |
| `CPU_THREADS` | `4` | CPU threads for translation. Lower it if the game stutters. |
| `POLL_SECONDS` | `0.1` | Pause between screen checks. Raise it to use less CPU or if lines are cut off. |

## Tips

- Set the game's text speed to instant.
- Keep the box tight, without buttons, animations or the blinking "next" icon.
- Translations are saved to `debug_log.txt` in the folder you run the script from.
- Sugoi v4 translates each line without earlier context, so it can get "he", "she" or "I" wrong.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | The script is running on a different Python. Use `py -3.13`. |
| `DLL load failed` | Install the Microsoft Visual C++ Redistributable (x64). |
| `pip` is not recognized | Use `py -3.13 -m pip` as shown above. |
| Nothing gets translated | Use windowed or borderless mode and select the region again. |
| Window says "An error occurred" | Read the `[ERROR]` line in the terminal. |
| Slow | Compare the `[OCR ...]` and `[Sugoi v4 ...]` times in the terminal to see which step is slow. |
