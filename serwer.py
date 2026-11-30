from npc import process
import voices
provider_config={}
import time, threading, ctypes, os, json, re, getpass, urllib.request, urllib.error, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape
def choose_voice():
 print("\n=== KRONIKI - WYBOR NARRACJI ===")
 print("1. Lokalny glos systemowy (bez klucza Azure)")
 print("2. Azure Neural - Marek (meski, domyslny)")
 print("3. Azure Neural - Zofia (kobiecy)")
 print("4. Azure Neural - Agnieszka (kobiecy)")
 print("5. Bez narracji glosowej")
 print("6. Google Cloud TTS")
 print("7. Amazon Polly")
 print("8. ElevenLabs")
 print("9. Piper TTS (offline)")
 while True:
  choice=input("Wybierz [1-9, Enter = 1]: ").strip() or '1'
  if choice in tuple('123456789'): break
  print('Nieprawidlowy wybor.')
 voice={'2':'pl-PL-MarekNeural','3':'pl-PL-ZofiaNeural','4':'pl-PL-AgnieszkaNeural'}.get(choice,'pl-PL-MarekNeural')
 if choice in '6789':
  result=voices.configure(choice)
  if result:
   provider_config.update(result[1]); return ('','',result[0],voice,True)
  print('Brak poprawnej konfiguracji. Tryb lokalny.')
  return ('','','local',voice,True)
 if choice in ('1','5'): return ('','westeurope','local',voice,choice!='5')
 key=os.environ.get('AZURE_SPEECH_KEY') or getpass.getpass('Klucz Azure Speech (Enter = tryb lokalny): ').strip()
 if not key: return ('','westeurope','local',voice,True)
 while True:
  region=(os.environ.get('AZURE_SPEECH_REGION') or input('Region zasobu Azure [westeurope]: ').strip() or 'westeurope').lower()
  if re.fullmatch(r'[a-z0-9]+',region): break
  print('Nieprawidlowy region. Uzywam trybu lokalnego.')
  return ('','westeurope','local',voice,True)
 return (key,region,'azure',voice,True)
ROOT=Path(__file__).resolve().parent
VERSION=(ROOT/'VERSION.txt').read_text().strip()
if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',VERSION): raise RuntimeError('Nieprawidlowy VERSION.txt')
HTML=ROOT/('Kroniki_v'+VERSION.replace('.','_')+'.html')
if not HTML.is_file(): raise RuntimeError('Brak pliku interfejsu: '+HTML.name+' - zainstaluj pelny pakiet naprawczy.')
key,region,engine,voice,enabled=choose_voice()
last_seen=time.monotonic()
started=False
class Handler(BaseHTTPRequestHandler):
 def reply(self,code,data,typ='text/plain; charset=utf-8'):
  self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
 def do_GET(self):
  if self.path in ('/','/'+HTML.name,'/Kroniki_v0_15.html'): self.reply(200,HTML.read_text(encoding='utf-8').replace('/*STARTUP_VOICE_CONFIG*/null',json.dumps({'engine':engine,'voice':voice,'enabled':enabled,'azureAvailable':bool(key), 'configuredEngine':engine})).encode('utf-8'),'text/html; charset=utf-8')
  else: self.reply(404,b'Not found')
 def do_POST(self):
  global last_seen, started
  if self.path in ('/heartbeat','/leave'):
   if self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}': return self.reply(403,b'Forbidden')
   if self.path=='/heartbeat': started=True; last_seen=time.monotonic()
   return self.reply(200,b'OK')
  if self.path=='/npc':
   if self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}': return self.reply(403,b'Forbidden')
   try:
    n=int(self.headers.get('Content-Length','0')); assert 0<n<=16000
    result=process(json.loads(self.rfile.read(n))); return self.reply(200,json.dumps(result,ensure_ascii=False).encode(),'application/json; charset=utf-8')
   except Exception: return self.reply(400,b'NPC request failed')
  if self.path!='/tts' or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}': return self.reply(403,b'Forbidden')
  if engine=='local': return self.reply(503,b'Brak konfiguracji TTS')
  try:
   n=int(self.headers.get('Content-Length','0')); assert 0<n<=30000
   r=json.loads(self.rfile.read(n)); t=r['text']; v=r['voice']; assert isinstance(t,str) and 0<len(t)<=5000 and v in ('pl-PL-ZofiaNeural','pl-PL-AgnieszkaNeural','pl-PL-MarekNeural')
   volume=max(0,min(100,int(r.get('volume',100)))); rate=max(-60,min(0,int(r['rate']))); pitch=max(-30,min(10,int(r['pitch'])))
  except Exception: return self.reply(400,b'Nieprawidlowe dane')
  if engine!='azure':
   try:
    data,typ=voices.synth(engine,provider_config,t,r.get('role','mg'),rate,pitch); return self.reply(200,data,typ)
   except urllib.error.HTTPError as e: return self.reply(502,f'TTS HTTP {e.code}'.encode())
   except Exception: return self.reply(502,b'TTS unavailable')
  ssml=f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="pl-PL"><voice name="{v}"><prosody rate="{rate:+d}%" pitch="{pitch:+d}%" volume="{volume}">{escape(t)}</prosody></voice></speak>'
  req=urllib.request.Request(f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1',data=ssml.encode(),headers={'Ocp-Apim-Subscription-Key':key,'Content-Type':'application/ssml+xml','X-Microsoft-OutputFormat':'audio-24khz-96kbitrate-mono-mp3','User-Agent':'Kroniki-v06'})
  try:
   with urllib.request.urlopen(req,timeout=35) as res: data=res.read()
  except urllib.error.HTTPError as e: return self.reply(502,f'Azure HTTP {e.code}'.encode())
  except Exception: return self.reply(502,b'Blad polaczenia z Azure')
  self.reply(200,data,'audio/mpeg')
server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
def watchdog():
 while True:
  time.sleep(1)
  if time.monotonic()-last_seen>(35 if started else 120):
   server.shutdown(); return
url='http://127.0.0.1:8765/'
print('Gra: '+url)
webbrowser.open(url)
if os.name=='nt':
 hwnd=ctypes.windll.kernel32.GetConsoleWindow()
 if hwnd: ctypes.windll.user32.ShowWindow(hwnd,0)
threading.Thread(target=watchdog,daemon=True).start()
try: server.serve_forever()
except KeyboardInterrupt: pass
finally: server.server_close()
