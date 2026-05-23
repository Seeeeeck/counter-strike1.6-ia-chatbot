import os
import time
import re
import ctypes
import requests
import pyautogui
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY   = os.getenv("GROQ_API_KEY")
GROQ_MODEL     = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
CS_LOG_PATH    = os.getenv("CS_LOG_PATH")
CS_CSTRIKE_DIR = os.getenv("CS_CSTRIKE_DIR")
MY_NICK        = os.getenv("MY_NICK", "").lower()
BOT_BIND_KEY   = os.getenv("BOT_BIND_KEY", "f11").lower()
SENDER_MODE    = os.getenv("SENDER_MODE", "dryrun")
MIN_DELAY      = float(os.getenv("MIN_SECONDS_BETWEEN_REPLIES", "8"))
SYSTEM_PROMPT  = os.getenv("SYSTEM_PROMPT", "Eres un jugador de Counter-Strike 1.6. Responde en español corto y coloquial, máximo 25 palabras.")

CFG_FILE = os.path.join(CS_CSTRIKE_DIR, "bot_reply.cfg")

CHAT_PATTERN = re.compile(r"^(.+?) : (.+)$")

# Tabla de virtual-key codes para teclas de función
_VK_MAP = {
    "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73,
    "f5": 0x74, "f6": 0x75, "f7": 0x76, "f8": 0x77,
    "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
}
# Scan codes (XT set 1) para PostMessage
_SCAN_MAP = {
    "f1": 0x3B, "f2": 0x3C, "f3": 0x3D, "f4": 0x3E,
    "f5": 0x3F, "f6": 0x40, "f7": 0x41, "f8": 0x42,
    "f9": 0x43, "f10": 0x44, "f11": 0x57, "f12": 0x58,
}
WM_KEYDOWN = 0x0100
WM_KEYUP   = 0x0101

_user32   = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32

class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk",         ctypes.c_ushort),
        ("wScan",       ctypes.c_ushort),
        ("dwFlags",     ctypes.c_ulong),
        ("time",        ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]

class _INPUTunion(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT)]

class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("union", _INPUTunion)]


def _send_input_key(vk_code: int, key_up: bool = False):
    extra = ctypes.c_ulong(0)
    flags = 0x0002 if key_up else 0
    inp = _INPUT(
        type=1,
        union=_INPUTunion(ki=_KEYBDINPUT(
            wVk=vk_code, wScan=0, dwFlags=flags,
            time=0, dwExtraInfo=ctypes.pointer(extra),
        ))
    )
    _user32.SendInput(1, ctypes.pointer(inp), ctypes.sizeof(inp))


def _force_foreground(hwnd: int):
    """Fuerza foco a hwnd usando AttachThreadInput para bypassear restricciones de Windows."""
    fg_hwnd  = _user32.GetForegroundWindow()
    if fg_hwnd == hwnd:
        return
    fg_tid     = _user32.GetWindowThreadProcessId(fg_hwnd, None)
    target_tid = _user32.GetWindowThreadProcessId(hwnd, None)
    cur_tid    = _kernel32.GetCurrentThreadId()

    _user32.AttachThreadInput(cur_tid, fg_tid, True)
    _user32.AttachThreadInput(target_tid, fg_tid, True)
    _user32.BringWindowToTop(hwnd)
    _user32.ShowWindow(hwnd, 9)       # SW_RESTORE
    _user32.SetForegroundWindow(hwnd)
    _user32.AttachThreadInput(cur_tid, fg_tid, False)
    _user32.AttachThreadInput(target_tid, fg_tid, False)


def _find_cs_hwnd() -> int:
    for title in ("Counter-Strike", "Counter-Strike - Valve", "Half-Life"):
        hwnd = _user32.FindWindowW(None, title)
        if hwnd:
            print(f"[DEBUG] Ventana CS encontrada: '{title}' hwnd={hwnd}")
            return hwnd
    return 0


def _press_key_hardware(key: str):
    vk   = _VK_MAP.get(key.lower())
    scan = _SCAN_MAP.get(key.lower(), 0)
    if vk is None:
        pyautogui.press(key)
        return

    hwnd = _find_cs_hwnd()
    if hwnd:
        # PostMessage inyecta WM_KEYDOWN directo al message loop de GoldSrc,
        # sin depender de foco ni privilegios.
        lp_down = (scan << 16) | 1
        lp_up   = 0xC0000000 | (scan << 16) | 1
        _user32.PostMessageW(hwnd, WM_KEYDOWN, vk, lp_down)
        time.sleep(0.05)
        _user32.PostMessageW(hwnd, WM_KEYUP, vk, lp_up)
        print(f"[DEBUG] PostMessage WM_KEYDOWN F11 -> hwnd={hwnd}")
    else:
        print("[WARN] Ventana de CS no encontrada, usando SendInput...")
        _send_input_key(vk, key_up=False)
        time.sleep(0.05)
        _send_input_key(vk, key_up=True)

last_reply_time = 0.0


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
            {"role": "user", "content": f"{nick} dice en el chat: {message}"},
        ],
        "max_tokens": 60,
        "temperature": 0.9,
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=10)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def sanitize(text: str) -> str:
    # CS 1.6 no permite comillas en el say, las reemplazamos
    return text.replace('"', "'").replace("\n", " ").strip()


def send_to_cs(reply: str):
    safe = sanitize(reply)

    # Escribir el cfg que CS va a ejecutar
    with open(CFG_FILE, "w", encoding="utf-8") as f:
        f.write(f'say "{safe}"\n')

    if SENDER_MODE == "dryrun":
        print(f"[DRYRUN] cfg escrito: say \"{safe}\"")
        print(f"[DRYRUN] habría presionado: {BOT_BIND_KEY.upper()}\n")
        return

    # Dar medio segundo para que CS tenga el cfg listo
    time.sleep(0.5)

    # Presionar la tecla bindeada
    print(f"[DEBUG] Intentando presionar {BOT_BIND_KEY.upper()}...")
    _press_key_hardware(BOT_BIND_KEY)
    print(f"[ENVIADO] Tecla {BOT_BIND_KEY.upper()} presionada -> say \"{safe}\"\n")


def tail_log(path: str):
    global last_reply_time

    print("=" * 50)
    print(f"[BOT] Log: {path}")
    print(f"[BOT] CFG: {CFG_FILE}")
    print(f"[BOT] Modo: {SENDER_MODE}  |  Tecla: {BOT_BIND_KEY.upper()}  |  Cooldown: {MIN_DELAY}s")
    print(f"[BOT] Mi nick (ignorado): {MY_NICK}")
    if SENDER_MODE == "keyboard":
        print("[BOT] IMPORTANTE: CS 1.6 debe estar en foco cuando llegue un mensaje")
        print(f"[BOT] Asegurate de tener en CS: bind \"{BOT_BIND_KEY.upper()}\" \"exec bot_reply.cfg\"")
    print("=" * 50)
    print("[BOT] Escuchando chat...\n")

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        f.seek(0, 2)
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

            nick    = match.group(1).strip()
            message = match.group(2).strip()

            if nick.lower() == MY_NICK:
                continue

            print(f"[CHAT] {nick}: {message}")

            # Cooldown anti-spam
            elapsed = time.time() - last_reply_time
            if elapsed < MIN_DELAY:
                wait = MIN_DELAY - elapsed
                print(f"[BOT] Cooldown activo, esperando {wait:.1f}s...\n")
                time.sleep(wait)

            try:
                reply = ask_groq(nick, message)
                print(f"[GROQ] {reply}")
                send_to_cs(reply)
                last_reply_time = time.time()
            except Exception as e:
                print(f"[ERROR] {e}\n")


if __name__ == "__main__":
    if not CS_LOG_PATH or not os.path.exists(CS_LOG_PATH):
        print(f"[ERROR] No se encontró el log: {CS_LOG_PATH}")
        print("Revisá CS_LOG_PATH en el .env")
        exit(1)

    if not CS_CSTRIKE_DIR or not os.path.isdir(CS_CSTRIKE_DIR):
        print(f"[ERROR] No se encontró la carpeta cstrike: {CS_CSTRIKE_DIR}")
        print("Revisá CS_CSTRIKE_DIR en el .env")
        exit(1)

    tail_log(CS_LOG_PATH)
