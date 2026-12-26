import ctypes
import re
import sys
import threading
import time
import tkinter as tk

import numpy as np
from deep_translator import GoogleTranslator
from meikiocr import MeikiOCR
from PIL import ImageGrab

# Without this, Windows display scaling (125%, 150%) captures the wrong area
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass

# ---- Settings ----
TRANSLATOR = "offline"   # "offline" = Sugoi v4 on CPU, "google" = lightest (needs internet)
CPU_THREADS = 4          # lower this if the game stutters
POLL_SECONDS = 0.1

JAPANESE = re.compile(r"[\u3040-\u30FF\u4E00-\u9FFF]")
SENTENCE_END = re.compile(r"(?<=[。！？!?])(?![。！？!?」』）])")

capture_region = None
selection_window = None
cache = {}
google = GoogleTranslator(source="ja", target="en")
model = sp_ja = sp_en = None


def load_translator():
    global model, sp_ja, sp_en
    if TRANSLATOR != "offline":
        return
    import ctranslate2
    import sentencepiece
    from huggingface_hub import snapshot_download

    path = snapshot_download("entai2965/sugoi-v4-ja-en-ctranslate2")
    model = ctranslate2.Translator(path, device="cpu", compute_type="int8",
                                   intra_threads=CPU_THREADS)
    sp_ja = sentencepiece.SentencePieceProcessor(path + "/spm/spm.ja.nopretok.model")
    sp_en = sentencepiece.SentencePieceProcessor(path + "/spm/spm.en.nopretok.model")
    # Warm up now so the first real line is not slow
    model.translate_batch([sp_ja.encode("こんにちは。", out_type=str)])


def translate(text):
    """Return (english, engine)."""
    if text in cache:
        return cache[text], "cache"

    if model is None:
        english, engine = google.translate(text), "Google"
    else:
        # One sentence at a time, so long text boxes don't lose sentences
        sentences = [p for p in SENTENCE_END.split(text) if p]
        results = model.translate_batch(
            [sp_ja.encode(p, out_type=str) for p in sentences],
            beam_size=3, no_repeat_ngram_size=3, disable_unk=True)
        english = " ".join(sp_en.decode(r.hypotheses[0]) for r in results)
        engine = "Sugoi v4"

    cache[text] = english
    return english, engine


def show(text):
    # Tkinter must only be touched from the main thread
    root.after(0, lambda: translation_label.config(text=text))


def worker():
    ocr = MeikiOCR()  # downloads its models on first run
    show("Loading translator (first run downloads about 1 GB)...")
    load_translator()
    show("Ready. Click 'Select Region'.")

    region = frame = None
    current = previous = done = ""

    while True:
        time.sleep(POLL_SECONDS)
        if not capture_region or selection_window:
            continue
        try:
            if region != capture_region:
                region, frame, previous, done = capture_region, None, "", ""

            shot = ImageGrab.grab(bbox=region, all_screens=True).convert("RGB")
            new_frame = np.array(shot)[:, :, ::-1].copy()  # RGB to BGR

            # Only run OCR when the pixels actually changed
            if frame is None or not np.array_equal(frame, new_frame):
                frame = new_frame
                ocr_start = time.time()
                lines = ocr.run_ocr(frame)
                print(f"[OCR {time.time() - ocr_start:.2f}s]")
                current = "".join(l["text"] for l in lines if l["text"])

            # Same text twice in a row = the typewriter effect has finished
            stable = current == previous
            previous = current
            if not stable or current == done or not JAPANESE.search(current):
                continue

            start = time.time()
            english, engine = translate(current)
            done = current
            show(english)
            print(f"[{engine} {time.time() - start:.2f}s] {current} -> {english}")

            with open("debug_log.txt", "a", encoding="utf-8") as f:
                f.write(f"JP: {current}\nEN: {english}\n\n")

        except Exception as e:
            print(f"[ERROR] {e}")
            show("An error occurred. Check console.")
            time.sleep(1)


def select_region():
    global selection_window

    if selection_window:
        return

    selection_window = tk.Toplevel(root)
    selection_window.attributes("-fullscreen", True)
    selection_window.attributes("-alpha", 0.3)
    selection_window.attributes("-topmost", True)

    canvas = tk.Canvas(selection_window, bg="gray", highlightthickness=0, cursor="cross")
    canvas.pack(fill=tk.BOTH, expand=True)
    start = {}

    def close(_=None):
        global selection_window
        selection_window.destroy()
        selection_window = None

    def press(e):
        start.update(x=e.x_root, y=e.y_root, cx=e.x, cy=e.y)

    def drag(e):
        canvas.delete("rect")
        canvas.create_rectangle(start["cx"], start["cy"], e.x, e.y,
                                outline="red", width=2, tags="rect")

    def release(e):
        global capture_region
        x1, x2 = sorted((start["x"], e.x_root))
        y1, y2 = sorted((start["y"], e.y_root))
        close()
        if x2 - x1 < 10 or y2 - y1 < 10:
            translation_label.config(text="Invalid selection! Try again.")
            return
        capture_region = (x1, y1, x2, y2)

    canvas.bind("<ButtonPress-1>", press)
    canvas.bind("<B1-Motion>", drag)
    canvas.bind("<ButtonRelease-1>", release)
    selection_window.bind("<Escape>", close)
    selection_window.focus_force()


root = tk.Tk()
root.title("VN Live Translator")
root.geometry("600x250")
root.configure(bg="black")
root.attributes("-topmost", True)
root.attributes("-alpha", 0.88)

tk.Button(root, text="Select Region", command=select_region).pack(pady=10)

translation_label = tk.Label(root, text="Loading...", fg="white", bg="black",
                             font=("Arial", 16, "bold"), wraplength=580, justify="left")
translation_label.pack(expand=True, fill="both")

threading.Thread(target=worker, daemon=True).start()
root.mainloop()
