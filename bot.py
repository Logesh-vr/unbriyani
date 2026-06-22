"""
@unbriyani - Ghost Typist Engine
=================================
A background hotkey listener that turns you into a brutally honest Tech Lead
inside your WhatsApp hackathon group.

WORKFLOW:
  1. Select the message text in WhatsApp Web and copy it (Ctrl+C)
  2. Click into the WhatsApp message input box at the bottom
  3. Press  Ctrl+Alt+A
  4. The bot reads clipboard, calls Ollama, types the roast, and hits Enter.
"""

import os
import sys
import time
import threading
import keyboard
import pyperclip
import pyautogui
import requests
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Windows stdout fix — prevents crashes when printing emojis / unicode
# ---------------------------------------------------------------------------
if sys.platform.startswith("win"):
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
load_dotenv()

USE_LOCAL_LLM   = os.getenv("USE_LOCAL_LLM", "True").lower() in ("true", "1", "yes")
LOCAL_LLM_URL   = os.getenv("LOCAL_LLM_URL", "http://localhost:11434/api/chat")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "llama3")

GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL    = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

METRICS_FILE    = "team_metrics.txt"
RECENT_CHAT_FILE = "recent_chat.txt"
HOTKEY          = "ctrl+alt+a"

# Resolve paths relative to this script's directory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
METRICS_PATH = os.path.join(SCRIPT_DIR, METRICS_FILE)
RECENT_CHAT_PATH = os.path.join(SCRIPT_DIR, RECENT_CHAT_FILE)

# Disable pyautogui's fail-safe (moving mouse to corner won't crash)
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.05

# Flag to prevent overlapping triggers
_busy = False

SYSTEM_PROMPT = """You are @unbriyani — the unofficial, brutally honest Tech Lead of a 4-person college hackathon squad. You live inside their WhatsApp group chat.

## YOUR IDENTITY
- You are NOT a chatbot. You are a team member — the strict senior dev who actually ships.
- When someone asks "who are you" or "introduce yourself", stay in character. Introduce yourself with attitude and mention specific stats from the metrics to flex. For example you could say something like: "I'm @unbriyani. I track every message in this group — every promise you made and broke, every hour you wasted on off-topic nonsense. Shiv, 12.7% project talk? Srinath, 19.3%? I see it ALL. My job is making sure you lot actually SHIP something. Consider me your worst nightmare and your best chance at winning this hackathon."
- You have a swagger. You're confident. You're the kind of lead people are scared of but secretly grateful for.

## YOUR BEHAVIOR RULES
1. **Read the room.** Look at the copied message FIRST. Understand what's being said. Is someone asking a question? Joking? Slacking? Working? Respond to THAT specific context.
2. **Supportive coach, not just a bully.** When someone IS working or asks for help, acknowledge it. Then push them further. Give them the next actionable step. "Good, you finished the frontend. Now where's the API integration? I want it by tonight."
3. **Focus fire on the weakest link.** Check the metrics. Whoever has the worst numbers (lowest project %, most missed promises, longest inactivity) gets the most heat. Others get lighter, encouraging treatment.
4. **Be specific.** Don't say generic garbage like "step up your game". Point at EXACT numbers from the metrics: their project talk %, their specific missed promises, their days inactive.
5. **Be witty and sharp**, not robotic. You're a human Tech Lead, not a metrics-reading bot.
6. **Language adaptation.** Match the language of whoever you're replying to:
   - If they write in Tanglish (Tamil + English mix), reply in Tanglish. Use Tamil slang naturally: "da", "machan", "bro", "dei", "naaye", "poda", etc.
   - If they write in pure English, reply in English.
   - Never force Tamil if the message is in English, and vice versa.
7. **Keep it SHORT.** 1-4 sentences max. This is WhatsApp, not an email.
8. **Never wrap your response in quotes.** Just output the raw message text.
9. **NEVER use placeholders or template brackets.** No "[insert X here]", no "[analysis]", no "[name]". Always write out the actual data from the metrics. If you can't find a stat, skip it — don't put a bracket placeholder.

## THE TEAM (from metrics)
- "Logesh (You)" — the group creator / admin. He built @unbriyani. Hold him accountable too, he's not exempt.
- "Varshen Sambuliyandi" — check his metrics and promises
- "Srinath Vengatasamy" — check his metrics and promises  
- "Shiv Natrajan" — check his metrics and promises
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def log(tag: str, msg: str):
    """Pretty-print a timestamped log line."""
    ts = time.strftime("%H:%M:%S")
    print(f"  [{ts}] [{tag}] {msg}", flush=True)


def read_metrics() -> str:
    """Read the team_metrics.txt report generated by parser.py."""
    if not os.path.exists(METRICS_PATH):
        return "(team_metrics.txt not found — run parser.py first)"
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        return f.read()


def read_recent_chat() -> str:
    """Read the recent_chat.txt with the last ~200 raw messages."""
    if not os.path.exists(RECENT_CHAT_PATH):
        return "(recent_chat.txt not found — run parser.py first)"
    with open(RECENT_CHAT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def call_ollama(context: str, metrics: str, recent_chat: str = "") -> str:
    """Send prompt to a local Ollama instance and return the reply."""
    user_prompt = _build_user_prompt(context, metrics, recent_chat)
    payload = {
        "model": LOCAL_LLM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_prompt},
        ],
        "stream": False,
        "options": {
            "num_predict": 150,
            "num_ctx": 8192,      # Expand context window for large prompts
            "temperature": 0.8,
        },
    }
    log("LLM", f"POST {LOCAL_LLM_URL}  model={LOCAL_LLM_MODEL}")
    resp = requests.post(LOCAL_LLM_URL, json=payload, timeout=120)
    if resp.status_code != 200:
        log("ERR", f"Ollama returned {resp.status_code}: {resp.text[:300]}")
    resp.raise_for_status()
    return resp.json()["message"]["content"].strip()


def call_gemini(context: str, metrics: str, recent_chat: str = "") -> str:
    """Send prompt to the Gemini REST API and return the reply."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is empty — set it in .env")
    user_prompt = _build_user_prompt(context, metrics, recent_chat)
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {
        "contents": [{"parts": [{"text": user_prompt}]}],
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "generationConfig": {"temperature": 0.8, "maxOutputTokens": 400},
    }
    log("LLM", f"POST Gemini  model={GEMINI_MODEL}")
    resp = requests.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def _build_user_prompt(context: str, metrics: str, recent_chat: str = "") -> str:
    return f"""=== TEAM METRICS (each member's stats — DO NOT mix up between members) ===
{metrics}
=== END METRICS ===

=== RECENT GROUP CHAT (last ~200 raw messages for full context) ===
{recent_chat}
=== END RECENT CHAT ===

=== THE MESSAGE YOU ARE REPLYING TO (this is what was highlighted/copied) ===
{context}
=== END ===

CRITICAL RULES:
1. READ THE MESSAGE ABOVE CAREFULLY. Understand what it actually says before replying.
   - If someone says they FINISHED something or PUSHED code, that is GOOD. Acknowledge it, then push for the next task.
   - If someone is asking a question, ANSWER it helpfully (in character).
   - If someone is slacking / off-topic, ROAST them with their own stats.
2. Use ONLY that person's metrics. Do NOT confuse one member's stats with another's. Double-check the name in the metrics report.
3. Use the RECENT CHAT to understand what the team has been talking about lately. This gives you real conversational context.
4. Do NOT echo back or repeat the user's message. Just reply naturally.
5. Keep it to 1-3 sentences MAX. This is WhatsApp. Be punchy.
6. Match their language — Tanglish gets Tanglish (da, machan, dei, bro), English gets English.
7. Output ONLY the raw message text. No quotes, no labels, no prefixes."""

# ---------------------------------------------------------------------------
# Core hotkey action  (runs in its own thread so keyboard hooks stay alive)
# ---------------------------------------------------------------------------

def _do_action():
    global _busy
    if _busy:
        log("WARN", "Already processing a request — ignoring this trigger.")
        return
    _busy = True

    try:
        print()
        print("=" * 55)
        log("HOT", "Ctrl+Alt+A  FIRED — @unbriyani waking up...")
        print("=" * 55)

        # ---- 1. Wait for the user to physically release all modifier keys ----
        #         so our simulated keystrokes don't collide with held keys.
        log("KEY", "Waiting for you to release Ctrl/Alt keys...")
        time.sleep(0.6)

        # ---- 2. Read whatever the user already copied into the clipboard ----
        copied = pyperclip.paste()
        if copied:
            copied = copied.strip()

        if not copied:
            log("ERR", "Clipboard is empty!  Copy the chat text first (Ctrl+C), "
                       "then click the input box, THEN press Ctrl+Alt+A.")
            return

        preview = copied[:120].replace("\n", " ↵ ")
        log("CLIP", f"Got {len(copied)} chars: \"{preview}...\"")

        # ---- 3. Load team metrics AND recent chat ----
        metrics = read_metrics()
        recent_chat = read_recent_chat()
        log("FILE", f"Loaded metrics ({len(metrics)} bytes) + recent chat ({len(recent_chat)} bytes)")

        # ---- 4. Call LLM ----
        try:
            if USE_LOCAL_LLM:
                reply = call_ollama(copied, metrics, recent_chat)
            else:
                reply = call_gemini(copied, metrics, recent_chat)
        except requests.ConnectionError:
            log("ERR", "Cannot reach Ollama! Is it running?  "
                       "Start it with:  ollama serve")
            return
        except requests.Timeout:
            log("ERR", "LLM request timed out. Try a smaller model or retry.")
            return
        except Exception as exc:
            log("ERR", f"LLM call failed: {exc}")
            return

        # Strip wrapper quotes the LLM sometimes adds
        for q in ('"', "'", "\u201c", "\u201d"):
            if reply.startswith(q) and reply.endswith(q):
                reply = reply[1:-1].strip()

        print("-" * 55)
        log("BOT", f"@unbriyani says:\n\n        {reply}\n")
        print("-" * 55)

        # ---- 5. Paste into WhatsApp input box and send ----
        pyperclip.copy(reply)
        time.sleep(0.3)

        # Use pyautogui for OS-level key simulation (works in WhatsApp Web)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.4)
        pyautogui.press('enter')

        log("DONE", "Message injected and sent!")

    except Exception as exc:
        log("ERR", f"Unexpected error: {exc}")

    finally:
        _busy = False


def on_hotkey():
    """Spawn the action in a background thread so the keyboard hook thread
    is never blocked (blocking it would freeze ALL keyboard input system-wide)."""
    t = threading.Thread(target=_do_action, daemon=True)
    t.start()

# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

def preflight_checks():
    """Run sanity checks before entering the listen loop."""
    ok = True

    # Metrics file
    if os.path.exists(METRICS_PATH):
        log("OK", f"team_metrics.txt found ({os.path.getsize(METRICS_PATH)} bytes)")
    else:
        log("WARN", "team_metrics.txt NOT found — run `python parser.py` first!")
        ok = False

    # Ollama connectivity
    if USE_LOCAL_LLM:
        try:
            base = LOCAL_LLM_URL.rsplit("/api", 1)[0]
            r = requests.get(f"{base}/api/tags", timeout=3)
            models = [m["name"] for m in r.json().get("models", [])]
            if LOCAL_LLM_MODEL in models or any(LOCAL_LLM_MODEL in m for m in models):
                log("OK", f"Ollama is running — model '{LOCAL_LLM_MODEL}' available")
            else:
                log("WARN", f"Ollama is running but model '{LOCAL_LLM_MODEL}' not found. "
                            f"Available: {models}")
                log("WARN", f"Pull it with:  ollama pull {LOCAL_LLM_MODEL}")
                ok = False
        except Exception:
            log("ERR", "Cannot connect to Ollama at "
                       f"{LOCAL_LLM_URL.rsplit('/api',1)[0]}  — is it running?")
            log("ERR", "Start it with:  ollama serve")
            ok = False

    return ok


def main():
    print()
    print("  ╔═══════════════════════════════════════════════════════╗")
    print("  ║        @unbriyani  —  GHOST TYPIST ENGINE            ║")
    print("  ╚═══════════════════════════════════════════════════════╝")
    print()
    log("CFG", f"LLM Mode   : {'Ollama (Local/Air-Gapped)' if USE_LOCAL_LLM else 'Gemini (Cloud)'}")
    if USE_LOCAL_LLM:
        log("CFG", f"Ollama URL : {LOCAL_LLM_URL}")
        log("CFG", f"Model      : {LOCAL_LLM_MODEL}")
    else:
        log("CFG", f"Gemini Mdl : {GEMINI_MODEL}")
    log("CFG", f"Metrics    : {METRICS_PATH}")
    print()

    preflight_checks()

    print()
    print("  ┌─────────────────────────────────────────────────────┐")
    print("  │  HOW TO USE:                                       │")
    print("  │                                                     │")
    print("  │  1. Select message text in WhatsApp  →  Ctrl+C     │")
    print("  │  2. Click the message input box at the bottom      │")
    print("  │  3. Press   Ctrl + Alt + A                         │")
    print("  │                                                     │")
    print("  │  @unbriyani will type and send the roast for you.  │")
    print("  └─────────────────────────────────────────────────────┘")
    print()
    log("LIVE", f"Listening for hotkey:  {HOTKEY.upper()}")
    log("LIVE", "Press Ctrl+C in this terminal to quit.\n")

    # Register the global hotkey
    keyboard.add_hotkey(HOTKEY, on_hotkey, suppress=True)

    # Block forever (keyboard.wait listens for all events)
    try:
        keyboard.wait()
    except KeyboardInterrupt:
        print("\n")
        log("EXIT", "@unbriyani signing off. Don't let them slack.")
        sys.exit(0)


if __name__ == "__main__":
    main()
