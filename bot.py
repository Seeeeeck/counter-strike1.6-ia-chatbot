import os
import time
import re
import requests
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
CS_LOG_PATH = os.getenv("CS_LOG_PATH")
MY_NICK = os.getenv("MY_NICK", "").lower()

# Patron de chat en qconsole.log: "nick : mensaje"
CHAT_PATTERN = re.compile(r"^(.+?) : (.+)$")

SYSTEM_PROMPT = (
    "Eres un jugador de Counter-Strike 1.6 chileno. "
    "Respondes en español chileno coloquial, con jerga gamer chilena. "
    "Tus respuestas son cortas, máximo 25 palabras. "
    "Nunca uses emojis. Suenas como un jugador real, no como un bot."
)


def ask_groq(nick: str, message: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"{nick} dice: {message}"},
        ],
        "max_tokens": 60,
        "temperature": 0.9,
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=10)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def tail_log(path: str):
    print(f"[BOT] Monitoreando: {path}")
    print(f"[BOT] Mi nick ignorado: {MY_NICK}")
    print("[BOT] Esperando mensajes en el chat...\n")

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        f.seek(0, 2)  # ir al final del archivo
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.3)
                continue

            line = line.strip()
            if not line:
                continue

            match = CHAT_PATTERN.match(line)
            if not match:
                continue

            nick, message = match.group(1).strip(), match.group(2).strip()

            # Ignorar mensajes propios
            if nick.lower() == MY_NICK:
                continue

            print(f"[CHAT] {nick}: {message}")
            try:
                reply = ask_groq(nick, message)
                print(f"[BOT -> respuesta]: {reply}\n")
            except Exception as e:
                print(f"[ERROR Groq]: {e}\n")


if __name__ == "__main__":
    if not CS_LOG_PATH or not os.path.exists(CS_LOG_PATH):
        print(f"[ERROR] No se encontró el log: {CS_LOG_PATH}")
        print("Revisá CS_LOG_PATH en el .env")
        exit(1)

    tail_log(CS_LOG_PATH)
