import os, getpass, json, urllib.request, base64, hashlib, hmac, datetime, subprocess, tempfile, pathlib, re

def ask(env, prompt, secret=False, default=''):
 return os.environ.get(env) or (getpass.getpass(prompt) if secret else input(prompt)).strip() or default

def configure(choice):
 c={}
 if choice=='6':
  c['key']=ask('GOOGLE_TTS_API_KEY','Google API key: ',True)
  if not c['key']: return None
  return 'google',c
 if choice=='7':
  c['key']=ask('AWS_ACCESS_KEY_ID','AWS access key ID: ',True); c['secret']=ask('AWS_SECRET_ACCESS_KEY','AWS secret access key: ',True); c['token']=ask('AWS_SESSION_TOKEN','AWS session token (Enter if absent): ',True); c['region']=ask('AWS_REGION','AWS region [eu-central-1]: ',default='eu-central-1')
  if not c['key'] or not c['secret'] or not re.fullmatch('[a-z0-9-]+',c['region']): return None
  return 'polly',c
 if choice=='8':
  c['key']=ask('ELEVENLABS_API_KEY','ElevenLabs API key: ',True); c['male']=ask('ELEVENLABS_MALE_VOICE','Male voice ID: '); c['female']=ask('ELEVENLABS_FEMALE_VOICE','Female voice ID: ',default=c['male']); c['elder']=ask('ELEVENLABS_ELDER_VOICE','Elder voice ID (Enter = male): ',default=c['male'])
  if not c['key'] or not all(re.fullmatch('[A-Za-z0-9_-]+',c[k]) for k in ('male','female','elder')): return None
  return 'elevenlabs',c
 if choice=='9':
  c['exe']=ask('PIPER_EXE','Path to piper.exe: ').strip('"'); c['male']=ask('PIPER_MODEL','Path to Polish .onnx model: ').strip('"'); c['female']=ask('PIPER_FEMALE_MODEL','Female .onnx model (Enter = same): ',default=c['male']).strip('"')
  if not all(pathlib.Path(c[k]).is_file() for k in ('exe','male','female')) or not all(pathlib.Path(c[k]+'.json').is_file() for k in ('male','female')): return None
  return 'piper',c

def post(url, body, headers):
 with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=headers),timeout=45) as r: return r.read()

def synth(engine,c,t,role,rate,pitch):
 female=role in ('waitress','female'); speed=max(.5,1+rate/100)
 if engine=='google':
  body=json.dumps({'input':{'text':t},'voice':{'languageCode':'pl-PL','name':'pl-PL-Wavenet-A' if female else 'pl-PL-Wavenet-B'},'audioConfig':{'audioEncoding':'MP3','speakingRate':speed,'pitch':max(-20,min(20,pitch/5))}}).encode()
  return base64.b64decode(json.loads(post('https://texttospeech.googleapis.com/v1/text:synthesize',body,{'Content-Type':'application/json','x-goog-api-key':c['key']}))['audioContent']),'audio/mpeg'
 if engine=='elevenlabs':
  v=c['female' if female else 'elder' if role=='elder' else 'male']; body=json.dumps({'text':t,'model_id':'eleven_multilingual_v2','voice_settings':{'speed':max(.7,min(1.2,speed))}}).encode()
  return post('https://api.elevenlabs.io/v1/text-to-speech/'+v,body,{'Content-Type':'application/json','xi-api-key':c['key'],'Accept':'audio/mpeg'}),'audio/mpeg'
 if engine=='piper':
  with tempfile.TemporaryDirectory() as d:
   out=str(pathlib.Path(d)/'speech.wav'); subprocess.run([str(pathlib.Path(c['exe']).resolve()),'--model',str(pathlib.Path(c['female' if female else 'male']).resolve()),'--output_file',out,'--length_scale',str(1/speed)],input=(t+'\n').encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=45,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)); return pathlib.Path(out).read_bytes(),'audio/wav'
 if engine=='polly':
  region=c['region']; host='polly.'+region+'.amazonaws.com'; stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'); day=stamp[:8]; scope=day+'/'+region+'/polly/aws4_request'; body=json.dumps({'OutputFormat':'mp3','Text':t,'VoiceId':'Ewa' if female else 'Jan','Engine':'standard','LanguageCode':'pl-PL'}).encode(); headers={'content-type':'application/json','host':host,'x-amz-date':stamp};
  if c['token']: headers['x-amz-security-token']=c['token']
  signed=';'.join(sorted(headers)); canonical='POST\n/v1/speech\n\n'+''.join(k+':'+headers[k]+'\n' for k in sorted(headers))+'\n'+signed+'\n'+hashlib.sha256(body).hexdigest(); sign=lambda k,m:hmac.new(k,m.encode(),hashlib.sha256).digest(); k=sign(sign(sign(sign(('AWS4'+c['secret']).encode(),day),region),'polly'),'aws4_request'); sig=sign(k,'AWS4-HMAC-SHA256\n'+stamp+'\n'+scope+'\n'+hashlib.sha256(canonical.encode()).hexdigest()).hex(); headers['Authorization']='AWS4-HMAC-SHA256 Credential='+c['key']+'/'+scope+', SignedHeaders='+signed+', Signature='+sig
  return post('https://'+host+'/v1/speech',body,headers),'audio/mpeg'
 raise ValueError('engine')
