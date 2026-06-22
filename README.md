# 🌶️ @unbriyani — WhatsApp Hackathon Tech Lead Bot

`@unbriyani` is a local, air-gapped Python accountability bot designed to act as a brutally honest, strict, yet ultimately supportive Tech Lead for a hackathon team. It keeps members on their toes by analyzing WhatsApp group exports and roasting slackers with real statistics while encouraging those making real progress.

---

## 🚀 How it Works

The system operates in two core phases:

```
[ WhatsApp Chat Export (.txt) ]
               │
               ▼
┌───────────────────────────────┐
│     Accountability Parser     │ ──► Generates `team_metrics.txt` (statistics)
│         (parser.py)           │ ──► Generates `recent_chat.txt` (last 200 messages)
└───────────────────────────────┘
               │
               ▼
┌───────────────────────────────┐
│      Ghost Typist Engine      │ ◄── Wakes up on [ Ctrl + Alt + A ]
│          (bot.py)             │ ◄── Reads clipboard input
└───────────────────────────────┘
               │
               ▼
┌───────────────────────────────┐
│          Local LLM            │ ◄── Feeds metrics & context into model
│           (Ollama)            │ ──► Generates Tanglish/English response
└───────────────────────────────┘
               │
               ▼
[ Automatically paste & send back into WhatsApp Web! ]
```

---

## 🛠️ Project Architecture

### 1. The Accountability Parser (`parser.py`)
Reads large WhatsApp chat exports (`.txt`) line-by-line using a memory-efficient generator.
- **Alias Mapping:** Maps `.` to `Logesh (You)`.
- **Topic Analysis:** Classifies messages into project-related vs. off-topic based on a dynamic dictionary of hackathon/development keywords.
- **Commitment Tracker:** Identifies deadlines, promises (e.g., "I will code the API tonight"), and checks off completed tasks.
- **Inactivity Tracker:** Measures the exact days since each team member was last active.
- **Outputs:**
  - `team_metrics.txt`: Parsed stats for each user (total messages, project vs. off-topic messages, inactive days, and pending/completed commitments).
  - `recent_chat.txt`: The last 200 messages in the group, serving as a rolling conversation context window.

### 2. The Ghost Typist Engine (`bot.py`)
A background hotkey listener that leverages Ollama (or Gemini) and automates GUI typing.
- **Hotkey Trigger:** `Ctrl + Alt + A`.
- **Dynamic Context Injection:** Reads both `team_metrics.txt` and `recent_chat.txt` to inject accurate team metrics and recent discussion history directly into the LLM system prompt.
- **Personality:** Brutally honest, uses Tanglish, targets the weakest link, avoids generic placeholders, and keeps responses concise (1-4 sentences).
- **GUI Automation (`pyautogui`):** Paste (`Ctrl + V`) and submit (`Enter`) the generated response directly into WhatsApp Web.

---

## 📦 Prerequisites

1. **Python:** Version 3.11 or newer.
2. **Local LLM Server:** [Ollama](https://ollama.com/) installed and running.
3. **Model:** `qwen2.5` or `llama3` pulled locally.
   ```bash
   ollama pull qwen2.5
   ```

---

## ⚙️ Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Logesh-vr/unbriyani.git
   cd unbriyani
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables:**
   Copy `.env.example` to `.env` and configure your settings:
   ```bash
   cp .env.example .env
   ```
   Modify `.env` as required:
   ```ini
   # If using local Ollama (highly recommended for air-gapped setup)
   USE_LOCAL_LLM=True
   LOCAL_LLM_URL=http://localhost:11434/api/chat
   LOCAL_LLM_MODEL=qwen2.5

   # Fallback / Cloud configuration
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```

4. **Add Chat Export:**
   Export your WhatsApp Group Chat *without media* and place the `.txt` file in the project root directory or inside a subfolder named `Whatsapp_chat`.

---

## 🎮 How to Use

1. **Run the parser** to generate metrics and recent chat files:
   ```bash
   python parser.py
   ```
   *(Run this occasionally when you export a new WhatsApp chat to update the bot's memory).*

2. **Start the background bot listener:**
   ```bash
   python bot.py
   ```

3. **Interact inside WhatsApp Web:**
   - **Step 1:** Select and copy (`Ctrl + C`) the message you want the bot to respond to, or copy a prompt like `@unbriyani who is slacking?`
   - **Step 2:** Click inside the WhatsApp message input text box.
   - **Step 3:** Press **`Ctrl + Alt + A`** on your keyboard.
   - **Step 4:** The bot will wake up, process the context with Ollama, construct a roast or feedback, type it into the input box, and press `Enter` to send it!

---

## 👥 Hackathon Squad

The bot tracks and analyzes accountability for:
- **Logesh** (Creator / Lead)
- **Varshen Sambuliyandi**
- **Srinath Vengatasamy**
- **Shiv Natrajan**

---

## 📝 License
This project is open-source under the [MIT License](LICENSE).
