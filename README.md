# CS 1.6 ia chat Bot

ChatBot que lee el chat de Counter-Strike 1.6 y responde cada mensaje automaticamente usando IA (Groq).

---

## Dependencias

Python 3.8+ requerido. Instala las dependencias con:

```
pip install requests python-dotenv pyautogui
```

| Paquete | Uso |
|---|---|
| `requests` | Llamadas a la API de Groq |
| `python-dotenv` | Leer el archivo `.env` |
| `pyautogui` | Fallback de teclado |

`ctypes` ya viene incluido con Python, no hace falta instalarlo.

---

## Configuracion paso a paso

### 1. Obtener API key de Groq

1. Entra a [https://console.groq.com](https://console.groq.com) y crea una cuenta
2. Ve a **API Keys** → **Create API Key**
3. Copia la key, la vas a necesitar en el `.env`

---

### 2. Configurar CS 1.6

#### Habilitar el log de consola (condebug)

Abre la consola de CS 1.6 con `~` y escribe:

```
condebug
```

Esto activa el guardado del log en `qconsole.log`. Para que se active siempre automaticamente, agrega esta linea al archivo `autoexec.cfg` dentro de la carpeta `cstrike`:

```
condebug
```

> El archivo `qconsole.log` se genera en la carpeta raiz de Half-Life:
> `C:\Program Files (x86)\Steam\steamapps\common\Half-Life\qconsole.log`

#### Ubicaciones del log segun instalacion

| Instalacion | Ruta del qconsole.log |
|---|---|
| Steam (por defecto) | `C:\Program Files (x86)\Steam\steamapps\common\Half-Life\qconsole.log` |
| Steam (disco D) | `D:\Steam\steamapps\common\Half-Life\qconsole.log` |
| No-Steam | La carpeta donde instalaste el juego, ej: `C:\CS16\qconsole.log` |

`CS_CSTRIKE_DIR` es la carpeta `cstrike` dentro de esa misma ruta:
`C:\Program Files (x86)\Steam\steamapps\common\Half-Life\cstrike`

#### Bindear la tecla del bot

En la consola de CS escribe:

```
bind "F11" "exec bot_reply.cfg"
```

Para que el bind persista entre sesiones, agregalo tambien al `autoexec.cfg`:

```
condebug
bind "F11" "exec bot_reply.cfg"
```

> Puedes cambiar `F11` por cualquier otra tecla de funcion. Si la cambias, actualiza `BOT_BIND_KEY` en el `.env`.

---

### 3. Crear el archivo .env

Copia `.env_example` a `.env`:

```
copy .env_example .env
```

Luego edita `.env` con tus datos:

```env
# Tu API key de Groq
GROQ_API_KEY=gsk_...

# Ruta al log de CS 1.6
CS_LOG_PATH=C:\Program Files (x86)\Steam\steamapps\common\Half-Life\qconsole.log

# Carpeta cstrike
CS_CSTRIKE_DIR=C:\Program Files (x86)\Steam\steamapps\common\Half-Life\cstrike

# Tu nick exacto como aparece en el chat (para que el bot no se responda a si mismo)
MY_NICK=TuNick

# Tecla bindeada en CS (debe coincidir con el bind del paso anterior)
BOT_BIND_KEY=F11

# "keyboard" para enviar al juego, "dryrun" para solo ver en consola sin enviar
SENDER_MODE=keyboard

# Segundos minimos entre respuestas
MIN_SECONDS_BETWEEN_REPLIES=8

# Personalidad del bot (edita a gusto)
SYSTEM_PROMPT=Eres un jugador de Counter-Strike 1.6. Responde en español coloquial, maximo 25 palabras. Sin emojis ni comillas. Suenas como un jugador real.
```

---

### 4. Ejecutar el bot

Abre una terminal (PowerShell o CMD) **como administrador** y ejecuta:

```
cd C:\Users\TuUsuario\Desktop\cs1.6gptbot
python bot.py
```

> Ejecutar como administrador es necesario si Steam o CS 1.6 estan corriendo con privilegios elevados.

---

## Modos de operacion

| `SENDER_MODE` | Comportamiento |
|---|---|
| `dryrun` | Solo muestra las respuestas en consola, no envia nada al juego. Util para probar. |
| `keyboard` | Escribe el cfg y presiona la tecla bindeada para que CS lo ejecute. |

---

## Solucion de problemas

**El bot no detecta mensajes del chat**
- Verifica que `condebug` este activo en CS
- Verifica que `CS_LOG_PATH` apunte al `qconsole.log` correcto
- El log debe existir antes de iniciar el bot (juega un poco en CS para generarlo)

**El bot detecta mensajes pero no envia**
- Verifica que el bind este puesto en CS: `bind "F11" "exec bot_reply.cfg"`
- Verifica que `BOT_BIND_KEY` en el `.env` coincida con la tecla bindeada
- Ejecuta la terminal como administrador

**El bot se responde a si mismo**
- Verifica que `MY_NICK` en el `.env` tenga exactamente tu nick como aparece en el chat
