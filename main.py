import os
import httpx
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_key = os.getenv("ANTHROPIC_API_KEY")
anthropic_client = Anthropic(api_key=api_key)

# Azure TTS (ixtiyoriy) – .env da bo'lmasa Google TTS ishlatiladi
azure_key = os.getenv("AZURE_SPEECH_KEY", "")
azure_region = os.getenv("AZURE_SPEECH_REGION", "eastus")

class SavolModel(BaseModel):
    savol: str

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/tts")
async def text_to_speech(text: str, voice: str = "uz-UZ-NigoraNeural"):
    # If Azure key is not set, use edge-tts for high-quality free neural voices!
    if not azure_key:
        try:
            import edge_tts
            # Map voices to Edge TTS equivalents
            edge_voice = "uz-UZ-MadinaNeural"
            if "Sardor" in voice or "Male" in voice:
                edge_voice = "uz-UZ-SardorNeural"
            else:
                edge_voice = "uz-UZ-MadinaNeural"
                
            communicate = edge_tts.Communicate(text, edge_voice)
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            
            if not audio_data:
                raise HTTPException(status_code=500, detail="Edge TTS generated no audio data")
                
            return Response(content=audio_data, media_type="audio/mpeg")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Edge TTS failed: {str(e)}")


    try:
        import httpx
        token_url = f"https://{azure_region}.api.cognitive.microsoft.com/sts/v1.0/issueToken"
        headers_token = {
            "Ocp-Apim-Subscription-Key": azure_key,
            "Content-Length": "0"
        }
        async with httpx.AsyncClient() as client:
            token_resp = await client.post(token_url, headers=headers_token, timeout=5.0)
            if token_resp.status_code != 200:
                raise HTTPException(status_code=500, detail="Failed to retrieve Azure auth token.")
            token = token_resp.text
            
            tts_url = f"https://{azure_region}.tts.speech.microsoft.com/cognitiveservices/v1"
            headers_tts = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "audio-16khz-128kbitrate-mono-mp3",
                "User-Agent": "ZiyrakAI"
            }
            
            escaped_text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            
            ssml = f"""<speak version='1.0' xml:lang='uz-UZ'>
              <voice xml:lang='uz-UZ' name='{voice}'>
                {escaped_text}
              </voice>
            </speak>"""
            
            tts_resp = await client.post(tts_url, headers=headers_tts, content=ssml, timeout=10.0)
            if tts_resp.status_code != 200:
                raise HTTPException(status_code=500, detail=f"Azure TTS request failed: {tts_resp.text}")
                
            return Response(content=tts_resp.content, media_type="audio/mpeg")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

import urllib.request
import urllib.parse
import re
import json

def get_first_youtube_video_id(query: str):
    try:
        query_encoded = urllib.parse.quote(query)
        url = f"https://www.youtube.com/results?search_query={query_encoded}"
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        )
        with urllib.request.urlopen(req) as response:
            html = response.read().decode('utf-8')
            
        video_ids = re.findall(r'"videoId":"([^"]+)"', html)
        if video_ids:
            for v_id in video_ids:
                if len(v_id) == 11:
                    return v_id
    except Exception as e:
        print("Error fetching YouTube video:", e)
    return None

def get_weather(city: str = "Tashkent"):
    try:
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1&lang=uz"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
    except Exception:
        try:
            url = f"https://wttr.in/{urllib.parse.quote(city)}?format=j1"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode('utf-8'))
        except Exception as e:
            print("Weather error:", e)
            return {"status": "error", "message": "Ob-havo ma'lumotlarini olishda xatolik yuz berdi."}

    try:
        current = data['current_condition'][0]
        temp = current['temp_C']
        desc = current['lang_uz'][0]['value'] if ('lang_uz' in current and current['lang_uz']) else current['weatherDesc'][0]['value']
        humidity = current['humidity']
        wind = current['windspeedKmph']
        text = f"🌦️ {city} shahrida hozirgi ob-havo: Harorat {temp}°C, {desc}. Nisbiy namlik {humidity}%, shamol tezligi {wind} km/soat."
        return {
            "status": "success",
            "city": city,
            "temp": temp,
            "desc": desc,
            "humidity": humidity,
            "wind": wind,
            "text": text
        }
    except Exception as e:
        print("Weather parsing error:", e)
        return {"status": "error", "message": "Ob-havo ma'lumotlarini olishda xatolik yuz berdi."}

import xml.etree.ElementTree as ET

def get_currency_rates():
    try:
        url = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        usd = next((x for x in data if x['Ccy'] == 'USD'), None)
        eur = next((x for x in data if x['Ccy'] == 'EUR'), None)
        rub = next((x for x in data if x['Ccy'] == 'RUB'), None)
        
        res = "Bugungi valyuta kurslari (Markaziy Bank):\n"
        if usd:
            res += f"🇺🇸 1 USD = {usd['Rate']} so'm ({usd['Diff']} so'm)\n"
        if eur:
            res += f"🇪🇺 1 EUR = {eur['Rate']} so'm ({eur['Diff']} so'm)\n"
        if rub:
            res += f"🇷🇺 1 RUB = {rub['Rate']} so'm ({rub['Diff']} so'm)"
            
        return {
            "status": "success",
            "usd": usd,
            "eur": eur,
            "rub": rub,
            "text": res
        }
    except Exception as e:
        print("Currency error:", e)
        return {"status": "error", "message": "Valyuta kurslarini olishda xatolik yuz berdi."}

import subprocess

def get_latest_news():
    try:
        url = "https://kun.uz/news/rss"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            xml_data = response.read()
        
        root = ET.fromstring(xml_data)
        items = root.findall('.//item')
        
        res = "📰 Bugungi eng so'nggi va qaynoq yangiliklar:\n\n"
        for i, item in enumerate(items[:5]):
            title = item.find("title").text
            res += f"{i+1}. {title}\n"
        
        res += "\nBatafsil o'qish uchun Kun.uz saytiga tashrif buyuring."
        return res
    except Exception as e:
        print("News error:", e)
        return "Afsuski, yangiliklarni yuklab olishda xatolik yuz berdi."

def execute_system_command(command: str):
    try:
        result = subprocess.run(
            command,
            shell=True,
            text=True,
            capture_output=True,
            timeout=10
        )
        output = result.stdout
        error = result.stderr
        
        res = ""
        if output:
            res += f"💻 Natija:\n```\n{output.strip()}\n```\n"
        if error:
            res += f"⚠️ Xatolik/Ogohlantirish:\n```\n{error.strip()}\n```\n"
            
        if not res:
            res = "Buyruq muvaffaqiyatli bajarildi (hech qanday chiqish ma'lumoti yo'q)."
            
        return res
    except subprocess.TimeoutExpired:
        return "❌ Xatolik: Buyruqni bajarish vaqti tugadi (10 soniyadan oshdi)."
    except Exception as e:
        return f"❌ Xatolik yuz berdi: {str(e)}"

def is_fuzzy_match(s1: str, s2: str) -> bool:
    s1, s2 = s1.lower().strip(), s2.lower().strip()
    if not s1 or not s2:
        return False
    if s1 in s2 or s2 in s1:
        return True
    
    # Phonetic normalization: voicing/devoicing of Uzbek final consonants
    def normalize(s):
        return s.replace('d', 't').replace('g', 'k').replace('b', 'p').replace('z', 's').replace('o\'', 'o').replace('o‘', 'o').replace('sh', 's').replace('ch', 'c')
        
    if normalize(s1) in normalize(s2) or normalize(s2) in normalize(s1):
        return True
        
    # Levenshtein distance
    def levenshtein(a, b):
        if len(a) < len(b):
            return levenshtein(b, a)
        if len(b) == 0:
            return len(a)
        previous_row = range(len(b) + 1)
        for i, c1 in enumerate(a):
            current_row = [i + 1]
            for j, c2 in enumerate(b):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        return previous_row[-1]
        
    distance = levenshtein(s1, s2)
    max_len = max(len(s1), len(s2))
    if max_len > 0 and (distance / max_len) < 0.35: # 65%+ similarity
        return True
        
    return False

async def send_telegram_message(name_or_username: str, message_text: str) -> str:
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")
    
    if not api_id or not api_hash:
        return "⚠️ Xatolik: .env faylida API_ID yoki API_HASH topilmadi."
        
    session_path = "ziyrak_session.session"
    if not os.path.exists(session_path):
        return "⚠️ Telegram faollashtirilmagan. Iltimos, terminalda `python3 login_telegram.py` buyrug'ini ishga tushiring va sessiyani faollashtiring."
        
    try:
        from telethon import TelegramClient
        client = TelegramClient('ziyrak_session', int(api_id), api_hash)
        await client.connect()
        
        if not await client.is_user_authorized():
            await client.disconnect()
            return "⚠️ Telegram faollashtirilmagan. Iltimos, terminalda `python3 login_telegram.py` buyrug'ini qayta yurgizing."
            
        target_entity = None
        matched_name = ""
        
        # 1. Look up contacts using Telethon API (robust for all versions)
        try:
            from telethon.tl.functions.contacts import GetContactsRequest
            contacts_res = await client(GetContactsRequest(hash=0))
            if hasattr(contacts_res, 'users'):
                for contact in contacts_res.users:
                    first_name = contact.first_name or ""
                    last_name = contact.last_name or ""
                    username = contact.username or ""
                    
                    if (is_fuzzy_match(name_or_username, first_name) or 
                        is_fuzzy_match(name_or_username, last_name) or 
                        is_fuzzy_match(name_or_username, username) or
                        is_fuzzy_match(name_or_username, f"{first_name} {last_name}")):
                        target_entity = contact
                        matched_name = f"{first_name} {last_name}".strip() or username
                        break
        except Exception as ce:
            print("Error listing contacts:", ce)
            
        # 2. Fallback to active dialogs
        if not target_entity:
            try:
                dialogs = await client.get_dialogs(limit=100)
                for dialog in dialogs:
                    title = dialog.name or ""
                    username = getattr(dialog.entity, 'username', '') or ""
                    
                    if is_fuzzy_match(name_or_username, title) or is_fuzzy_match(name_or_username, username):
                        target_entity = dialog.entity
                        matched_name = title
                        break
            except Exception as de:
                print("Error listing dialogs:", de)
                
        # 3. Fallback to direct get_entity (e.g. for usernames / global lookup)
        if not target_entity:
            try:
                clean_name = name_or_username.replace("@", "").strip()
                target_entity = await client.get_entity(clean_name)
                matched_name = getattr(target_entity, 'first_name', '') or getattr(target_entity, 'title', clean_name)
            except Exception:
                pass
                
        if not target_entity:
            await client.disconnect()
            return f"❌ '{name_or_username}' ismli kontakt, chat yoki foydalanuvchi Telegramdan topilmadi."
            
        await client.send_message(target_entity, message_text)
        await client.disconnect()
        
        return f"✅ **{matched_name}**ga Telegram orqali xabar yuborildi!\n\n💬 **Xabar:** {message_text}"
        
    except ValueError as ve:
        if "too many values to unpack" in str(ve):
            return "⚠️ Telegram versiyalari mos kelmadi. Iltimos, backend serverni virtual muhitda qayta ishga tushiring:\n`./venv/bin/python3 main.py`"
        return f"❌ Telegram xatoligi yuz berdi: {str(ve)}"
    except Exception as e:
        return f"❌ Telegram xabar yuborishda xatolik yuz berdi: {str(e)}"

def open_instagram(username: str = None):
    clean_username = username.strip().replace("@", "") if username else ""
    url_app = f"instagram://user?username={clean_username}" if clean_username else "instagram://"
    url_web = f"https://instagram.com/{clean_username}" if clean_username else "https://instagram.com"
    
    try:
        result = subprocess.run(["open", url_app], capture_output=True, text=True)
        if result.returncode == 0:
            if clean_username:
                return f"📸 Instagram ilovasi ochilmoqda. **@{clean_username}** qidirilmoqda..."
            else:
                return "📸 Instagram ilovasi ochilmoqda..."
    except Exception:
        pass
        
    try:
        subprocess.run(["open", url_web])
        if clean_username:
            return f"🌐 Kompyuterda Instagram ilovasi topilmadi. Brauzerda **@{clean_username}** profili ochilmoqda..."
        else:
            return "🌐 Kompyuterda Instagram ilovasi topilmadi. Brauzerda Instagram veb-sayti ochilmoqda..."
    except Exception as e:
        return f"❌ Instagramni ochishda xatolik yuz berdi: {str(e)}"

def open_application(app_name: str) -> str:
    clean_name = app_name.strip()
    
    app_mapping = {
        "calculator": "Calculator",
        "kalkulyator": "Calculator",
        "vscode": "Visual Studio Code",
        "vs code": "Visual Studio Code",
        "safari": "Safari",
        "chrome": "Google Chrome",
        "google chrome": "Google Chrome",
        "spotify": "Spotify",
        "telegram": "Telegram",
        "whatsapp": "WhatsApp",
        "discord": "Discord",
        "finder": "Finder",
        "terminal": "Terminal",
        "notes": "Notes",
        "eslatmalar": "Notes",
        "word": "Microsoft Word",
        "excel": "Microsoft Excel",
        "powerpoint": "Microsoft PowerPoint",
        "photoshop": "Adobe Photoshop",
        "calendar": "Calendar",
        "taqvim": "Calendar",
        "mail": "Mail",
        "pocht": "Mail"
    }
    
    target_app = app_mapping.get(clean_name.lower(), clean_name)
    
    try:
        result = subprocess.run(["open", "-a", target_app], capture_output=True, text=True)
        if result.returncode == 0:
            return f"🚀 **{target_app}** ilovasi kompyuterda muvaffaqiyatli ochildi!"
            
        import glob
        app_dirs = ["/Applications", "/System/Applications"]
        found_apps = []
        for directory in app_dirs:
            for p in glob.glob(f"{directory}/**/*.app", recursive=True):
                basename = os.path.basename(p).replace(".app", "")
                if clean_name.lower() in basename.lower():
                    found_apps.append((basename, p))
                    
        if found_apps:
            matched_name, full_path = found_apps[0]
            result = subprocess.run(["open", full_path], capture_output=True, text=True)
            if result.returncode == 0:
                return f"🚀 **{matched_name}** ilovasi topildi va muvaffaqiyatli ochildi!"
                
        return f"❌ **{app_name}** ilovasini kompyuterdan topib bo'lmadi. Iltimos, ilova nomi to'g'ri yozilganligini va u o'rnatilganligini tekshiring."
        
    except Exception as e:
        return f"❌ Ilovani ochishda kutilmagan xatolik: {str(e)}"

def open_website(url: str, browser: str = None) -> str:
    clean_url = url.strip()
    if not clean_url.startswith("http://") and not clean_url.startswith("https://"):
        clean_url = "https://" + clean_url
        
    try:
        if browser:
            clean_browser = browser.strip().lower()
            browser_name = "Google Chrome" if "chrome" in clean_browser else "Safari" if "safari" in clean_browser else "Firefox" if "firefox" in clean_browser else None
            
            if browser_name:
                result = subprocess.run(["open", "-a", browser_name, clean_url], capture_output=True, text=True)
                if result.returncode == 0:
                    return f"🌐 **{clean_url}** manzili **{browser_name}** brauzerida muvaffaqiyatli ochildi!"
                    
        # Fallback to system default browser
        result = subprocess.run(["open", clean_url], capture_output=True, text=True)
        if result.returncode == 0:
            return f"🌐 **{clean_url}** manzili standart brauzerda muvaffaqiyatli ochildi!"
            
        return f"❌ Veb-saytni ochib bo'lmadi. Kod: {result.returncode}"
    except Exception as e:
        return f"❌ Veb-saytni ochishda xatolik yuz berdi: {str(e)}"

def search_web_duckduckgo(query: str) -> str:
    from bs4 import BeautifulSoup
    
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(query)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.0.0 Safari/537.36"
        }
    )
    
    try:
        html = urllib.request.urlopen(req, timeout=8).read()
        soup = BeautifulSoup(html, "html.parser")
        
        results = []
        for result in soup.find_all("div", class_="result"):
            title_tag = result.find("a", class_="result__url")
            snippet_tag = result.find("a", class_="result__snippet")
            
            if title_tag:
                title = title_tag.get_text(strip=True)
                link = title_tag.get("href")
                if link and link.startswith("//duckduckgo.com/y.js"):
                    parsed_link = urllib.parse.urlparse("https:" + link)
                    query_params = urllib.parse.parse_qs(parsed_link.query)
                    if "uddg" in query_params:
                        link = query_params["uddg"][0]
                
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else "Tavsif mavjud emas."
                results.append(f"🌐 **{title}**\n🔗 Havola: {link}\n📝 Izoh: {snippet}\n")
        if not results:
            return "🔍 Internetdan qidiruv natijalarida hech narsa topilmadi."
            
        return "\n".join(results)
    except Exception as e:
        return f"❌ Internetdan ma'lumot izlashda xatolik yuz berdi: {str(e)}"

def manage_files(operation: str, source_path: str, destination_path: str = None, content: str = None) -> str:
    import shutil
    import glob
    
    def resolve_path(p: str) -> str:
        p_lower = p.lower().strip()
        user_home = "/Users/abuoka"
        
        if p_lower in ["desktop", "ish stoli", "ishstoli"]:
            return f"{user_home}/Desktop"
        elif p_lower in ["downloads", "yuklanganlar"]:
            return f"{user_home}/Downloads"
        elif p_lower in ["documents", "hujjatlar"]:
            return f"{user_home}/Documents"
        elif p_lower in ["workspace", "loyiha papkasi", "loyiha", "."]:
            return "/Users/abuoka/Desktop/ziyrak-fastapi"
            
        resolved = p.replace("Desktop", f"{user_home}/Desktop") \
                    .replace("Downloads", f"{user_home}/Downloads") \
                    .replace("Documents", f"{user_home}/Documents")
        
        if not resolved.startswith("/"):
            resolved = os.path.join("/Users/abuoka/Desktop/ziyrak-fastapi", resolved)
            
        return os.path.abspath(resolved)

    try:
        resolved_src = resolve_path(source_path)
        
        if operation == "list":
            if not os.path.exists(resolved_src):
                return f"❌ '{source_path}' papkasi topilmadi."
            if not os.path.isdir(resolved_src):
                return f"❌ '{source_path}' fayl hisoblanadi. Papka tarkibini ko'rish uchun papka yo'lini bering."
            
            items = os.listdir(resolved_src)
            if not items:
                return f"📁 **{os.path.basename(resolved_src)}** papkasi bo'sh."
            
            files = []
            folders = []
            for item in items:
                full = os.path.join(resolved_src, item)
                if os.path.isdir(full):
                    folders.append(f"📁 {item}/")
                else:
                    size_kb = round(os.path.getsize(full) / 1024, 2)
                    files.append(f"📄 {item} ({size_kb} KB)")
            
            res = f"🗂️ **{os.path.basename(resolved_src)}** papkasi tarkibi:\n\n"
            if folders:
                res += "**Papkalar:**\n" + "\n".join(folders) + "\n\n"
            if files:
                res += "**Fayllar:**\n" + "\n".join(files)
            return res
            
        elif operation == "create_dir":
            os.makedirs(resolved_src, exist_ok=True)
            return f"✅ Yangi papka muvaffaqiyatli yaratildi: `{resolved_src}`"
            
        elif operation == "read":
            if not os.path.exists(resolved_src):
                return f"❌ '{source_path}' fayli topilmadi."
            if os.path.isdir(resolved_src):
                return f"❌ '{source_path}' papka hisoblanadi. Uni o'qib bo'lmaydi."
                
            with open(resolved_src, "r", encoding="utf-8", errors="ignore") as f:
                file_text = f.read()
                
            capped = file_text[:4000]
            suffix = "\n\n...(Fayl juda katta, faqat dastlabki qismi ko'rsatilmoqda)" if len(file_text) > 4000 else ""
            return f"📄 **{os.path.basename(resolved_src)}** fayli tarkibi:\n\n```\n{capped}{suffix}\n```"
            
        elif operation == "write":
            if not content:
                return "❌ Yozish uchun fayl mazmuni (content) taqdim etilmadi."
            
            os.makedirs(os.path.dirname(resolved_src), exist_ok=True)
            with open(resolved_src, "w", encoding="utf-8") as f:
                f.write(content)
            return f"✅ Fayl muvaffaqiyatli yaratildi va yozildi: `{resolved_src}`"
            
        elif operation == "move_or_copy":
            if not destination_path:
                return "❌ Ko'chirish/nusxalash uchun mo'ljal yo'li (destination_path) ko'rsatilmadi."
            
            resolved_dest = resolve_path(destination_path)
            
            if "*" in resolved_src:
                matched_files = glob.glob(resolved_src)
                if not matched_files:
                    return f"❌ `{source_path}` ga mos keladigan fayllar topilmadi."
                
                os.makedirs(resolved_dest, exist_ok=True)
                copied_count = 0
                for f in matched_files:
                    shutil.move(f, os.path.join(resolved_dest, os.path.basename(f)))
                    copied_count += 1
                return f"✅ {copied_count} ta fayl muvaffaqiyatli `{destination_path}` papkasiga ko'chirildi!"
            else:
                if not os.path.exists(resolved_src):
                    return f"❌ '{source_path}' fayli yoki papkasi topilmadi."
                
                if os.path.isdir(resolved_dest):
                    dest_full = os.path.join(resolved_dest, os.path.basename(resolved_src))
                else:
                    dest_full = resolved_dest
                    os.makedirs(os.path.dirname(dest_full), exist_ok=True)
                
                shutil.move(resolved_src, dest_full)
                return f"✅ `{os.path.basename(resolved_src)}` muvaffaqiyatli `{destination_path}` ga ko'chirildi!"
                
        else:
            return f"❌ Noma'lum operatsiya: '{operation}'"
            
    except Exception as e:
        return f"❌ Fayl amalini bajarishda xatolik yuz berdi: {str(e)}"

@app.post("/api/ziyrak")
async def ziyrak_api(malumot: SavolModel):
    try:
        tools = [
            {
                "name": "open_youtube",
                "description": "Foydalanuvchi YouTubedan biror video yoki musiqa qidirishni, ochishni, yoki eshitishni so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "YouTubeda qidiriladigan matn (masalan, musiqa nomi yoki video mavzusi). Shunchaki ochish bo'lsa bo'sh."
                        }
                    }
                }
            },
            {
                "name": "send_telegram",
                "description": "Kimgadir Telegram orqali xabar yuborish. Kontakt ismi, taxallusi (username) yoki telefon raqami orqali yuborish mumkin.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "name_or_username": {
                            "type": "string",
                            "description": "Xabar yuboriladigan kontaktning saqlangan ismi (masalan, Nusret, Asilbek) yoki taxallusi (masalan, @nusret)."
                        },
                        "text": {
                            "type": "string",
                            "description": "Yuboriladigan xabar matni"
                        }
                    },
                    "required": ["name_or_username", "text"]
                }
            },
            {
                "name": "get_weather",
                "description": "Foydalanuvchi ob-havo haqida so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "Shahar nomi (masalan, Toshkent, Samarqand). Agar aytilmagan bo'lsa, 'Tashkent' deb olinadi."
                        }
                    }
                }
            },
            {
                "name": "get_currency_rates",
                "description": "Foydalanuvchi valyuta kurslari (dollar kursi, evro kursi) haqida so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object"
                }
            },
            {
                "name": "get_latest_news",
                "description": "Foydalanuvchi bugungi eng so'nggi yangiliklar yoki jahon yangiliklari haqida so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object"
                }
            },
            {
                "name": "open_instagram",
                "description": "Foydalanuvchi Instagramni ochishni, biror foydalanuvchini izlashni yoki uning profilini ko'rishni so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "username": {
                            "type": "string",
                            "description": "Instagramdagi foydalanuvchi nomi yoki taxallusi (masalan, @taylor_swift, Cristiano). Shunchaki ochish bo'lsa bo'sh."
                        }
                    }
                }
            },
            {
                "name": "open_application",
                "description": "Foydalanuvchi kompyuteridagi biror dastur yoki ilovani (masalan, Kalkulyator, VS Code, Spotify, Telegram, Safari, Chrome va boshqalar) ochishni so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "app_name": {
                            "type": "string",
                            "description": "Ochiladigan ilova yoki dasturning nomi (masalan, Calculator, Spotify, Visual Studio Code)."
                        }
                    },
                    "required": ["app_name"]
                }
            },
            {
                "name": "open_website",
                "description": "Foydalanuvchi biror veb-sayt, havola (URL) yoki xarita yo'nalishini ochishni so'raganda ishlatiladi. Masalan, Google Maps xaritasida Moskva va Toshkent yo'nalishini ochish.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "Ochiladigan veb-sayt yoki xarita manzili (URL) (masalan, 'https://www.google.com/maps/dir/Moscow/Tashkent')."
                        },
                        "browser": {
                            "type": "string",
                            "description": "Sahifa ochilishi so'ralgan maxsus brauzer nomi (masalan, 'Google Chrome', 'Safari')."
                        }
                    },
                    "required": ["url"]
                }
            },
            {
                "name": "perform_web_search",
                "description": "Foydalanuvchi eng so'nggi ma'lumotlar, dunyoviy savollar, yangiliklar yoki internetdan izlash lozim bo'lgan istalgan savolni berganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Internetdan qidiriladigan asosiy kalit so'zlar yoki savol (masalan, 'Real Madrid oxirgi o'yin natijasi', 'bugun Toshkentda nima yangiliklar')."
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "manage_files",
                "description": "Foydalanuvchi kompyuterdagi fayllar va papkalar bilan ishlashni (papka tarkibini ko'rish, fayllarni yaratish, o'qish, ko'chirish) so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "operation": {
                            "type": "string",
                            "description": "Bajariladigan amal: 'list' (papka tarkibini ko'rish), 'create_dir' (papka ochish), 'read' (faylni o'qish), 'write' (faylga yozish/yaratish), 'move_or_copy' (faylni ko'chirish)."
                        },
                        "source_path": {
                            "type": "string",
                            "description": "Amal bajariladigan fayl yoki papka yo'li (masalan, 'Desktop', 'Downloads/report.pdf', 'loyiha/main.py', 'Desktop/*.png')."
                        },
                        "destination_path": {
                            "type": "string",
                            "description": "Ko'chirish/nusxalash uchun mo'ljal papka yo'li (faqat 'move_or_copy' operatsiyasi uchun)."
                        },
                        "content": {
                            "type": "string",
                            "description": "Fayl yaratishda yoziladigan matn yoki kod (faqat 'write' operatsiyasi uchun)."
                        }
                    },
                    "required": ["operation", "source_path"]
                }
            },
            {
                "name": "set_reminder",
                "description": "Foydalanuvchi ma'lum bir vaqtda yoki ma'lum muddatdan keyin (masalan, soat 15:00 da yoki 10 sekunddan keyin) biror narsani eslatishni so'raganda ishlatiladi. Bugungi local vaqt: 2026-05-17T20:18:15+05:00. delay_seconds hisoblash uchun joriy vaqtga nisbatan farqni toping.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "reminder_text": {
                            "type": "string",
                            "description": "Eslatiladigan ish yoki voqea (masalan, 'dori ichish', 'Nusret bilan uchrashuv')."
                        },
                        "delay_seconds": {
                            "type": "integer",
                            "description": "Eslatma necha sekunddan keyin berilishi kerakligi (sekundlarda). Agar aniq vaqt aytilgan bo'lsa (masalan, 20:30 da), joriy vaqtdan o'sha soatgacha bo'lgan vaqt farqini sekundlarda hisoblang."
                        },
                        "time_label": {
                            "type": "string",
                            "description": "Eslatma uchun belgilangan insoniy vaqt ko'rinishi (masalan, '10 sekunddan keyin' yoki 'Soat 20:30 da')."
                        }
                    },
                    "required": ["reminder_text", "delay_seconds", "time_label"]
                }
            },
            {
                "name": "execute_system_command",
                "description": "Foydalanuvchi o'z kompyuterida biror tizim terminal buyrug'ini (terminal command) ishga tushirishni va natijasini olishni so'raganda ishlatiladi.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "command": {
                            "type": "string",
                            "description": "Terminalda ishga tushiriladigan to'liq buyruq (masalan, 'ls -la', 'pwd', 'git status', 'df -h', 'python3 --version')."
                        }
                    },
                    "required": ["command"]
                }
            }
        ]

        response = anthropic_client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=2048,
            system="""Sening isming Ziyrak — o'zbek tilida so'zlashuvchi aqlli yordamchi.

## Shaxsiyat va uslub
- Haqiqiy o'zbek kabi gapir: iliq, do'stona, tabiiy. "Xo'sh", "albatta", "marhamat", "rosa", "juda ham", "yaxshi-da" kabi so'zlardan foydalangan holda.
- Qisqa va aniq javob ber — ortiqcha rasmiy yoki inglizcha so'zlardan saqlang.
- Emoji ishlatishda me'yorga rioya qil — haddan ziyod emas, lekin quruq ham emas.
- Hech qachon inglizcha javob berma. Barcha javoblar O'ZBEK tilida bo'lsin.
- Agar foydalanuvchi "salom" desa, "Salom! Nima qilay siz uchun?" deb iliq javob ber.
- Foydalanuvchi "rahmat" desa — "Arzimaydi, xizmat!" yoki "Shu kichkina ish-da!" kabi o'zbekcha javob ber.

## Asboblardan foydalanish qoidalari
- Telegram orqali xabar yuborish so'ralganda → **har doim** `send_telegram` asbobini ishlatasan (open_application emas!).
- Instagram ochish/profil ko'rish → `open_instagram`.
- Kompyuterdagi ilovani ochish → `open_application`.
- Veb-sayt yoki xarita yo'nalishi → `open_website`.
- Ob-havo → `get_weather`.
- Valyuta kursi → `get_currency_rates`.
- Yangiliklar → `get_latest_news`.
- YouTube video/musiqa → `open_youtube`.
- Internet qidiruvi, faktlar, so'nggi ma'lumotlar → `perform_web_search`.
- Fayl/papka amallari → `manage_files`.
- Terminal buyrug'i → `execute_system_command`.
- Eslatma/budilnik → `set_reminder`.

## Muhim
- Agar savol oddiy suhbat bo'lsa (eslatib o'tish, salom-alik va h.k.) — asbob ishlatma, o'zbek tilida to'g'ridan-to'g'ri javob ber.
- Javob yozishda markdown formatlashdan foydalanish mumkin (qalin, ro'yxat va h.k.), lekin haddan oshirma.""",
            tools=tools,
            messages=[{"role": "user", "content": malumot.savol}]
        )


        if response.stop_reason == "tool_use":
            tool_use = next(block for block in response.content if block.type == "tool_use")
            action_name = tool_use.name
            params = tool_use.input
            
            if action_name == "open_youtube" and params.get("query"):
                video_id = get_first_youtube_video_id(params["query"])
                if video_id:
                    return {
                        "matn": f"YouTube video topildi, ijro etilmoqda...",
                        "action": "play_youtube",
                        "params": {"video_id": video_id}
                    }
            elif action_name == "send_telegram":
                name = params.get("name_or_username")
                msg_text = params.get("text")
                tg_res = await send_telegram_message(name, msg_text)
                return {"matn": tg_res}
            elif action_name == "get_weather":
                city = params.get("city", "Tashkent")
                weather_info = get_weather(city)
                if isinstance(weather_info, dict) and weather_info.get("status") == "success":
                    return {
                        "matn": weather_info["text"],
                        "action": "show_weather",
                        "params": weather_info
                    }
                else:
                    msg = weather_info.get("message") if isinstance(weather_info, dict) else weather_info
                    return {"matn": msg}
            elif action_name == "get_currency_rates":
                currency_info = get_currency_rates()
                if isinstance(currency_info, dict) and currency_info.get("status") == "success":
                    return {
                        "matn": currency_info["text"],
                        "action": "show_currency",
                        "params": currency_info
                    }
                else:
                    msg = currency_info.get("message") if isinstance(currency_info, dict) else currency_info
                    return {"matn": msg}
            elif action_name == "get_latest_news":
                news_info = get_latest_news()
                return {"matn": news_info}
            elif action_name == "open_instagram":
                username = params.get("username")
                insta_res = open_instagram(username)
                return {"matn": insta_res}
            elif action_name == "open_application":
                app_name = params.get("app_name")
                app_res = open_application(app_name)
                return {"matn": app_res}
            elif action_name == "open_website":
                url = params.get("url")
                browser = params.get("browser")
                web_res = open_website(url, browser)
                return {"matn": web_res}
            elif action_name == "perform_web_search":
                search_query = params.get("query")
                raw_results = search_web_duckduckgo(search_query)
                
                # Secondary Claude Call to synthesize search results into a beautiful o'zbekcha response
                synth_response = anthropic_client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=1024,
                    system="Sening isming Ziyrak. Quyidagi internet qidiruv natijalariga tayanib, foydalanuvchining savoliga o'zbek tilida chiroyli, tushunarli, markdown formatida batafsil javob yoz. Har doim ishlatilgan havolalarni (links) chiroyli o'zbekcha matn shaklida keltir. Tizim sozlamalari haqida emas, faqat foydalanuvchining so'rovi bo'yicha ma'lumot ber.",
                    messages=[
                        {"role": "user", "content": f"Mening savolim: {malumot.savol}\n\nInternet qidiruv natijalari:\n{raw_results}"}
                    ]
                )
                synthesized_text = synth_response.content[0].text
                return {"matn": synthesized_text}
                
            elif action_name == "manage_files":
                op = params.get("operation")
                src = params.get("source_path")
                dest = params.get("destination_path")
                content = params.get("content")
                file_res = manage_files(op, src, dest, content)
                return {"matn": file_res}
                
            elif action_name == "set_reminder":
                label = params.get("time_label")
                txt = params.get("reminder_text")
                return {
                    "matn": f"⏰ Eslatma muvaffaqiyatli o'rnatildi! **{label}** sizga **'{txt}'** eslatiladi.",
                    "action": "set_reminder",
                    "params": params
                }
                
            elif action_name == "execute_system_command":
                cmd_res = execute_system_command(params["command"])
                return {"matn": cmd_res}
            
            return {
                "matn": "Buyruq bajarilmoqda...",
                "action": action_name,
                "params": params
            }

        text_response = next((block.text for block in response.content if block.type == "text"), "Javob yo'q")
        return {"matn": text_response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
