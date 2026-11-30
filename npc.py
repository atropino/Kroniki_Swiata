from innkeeper import update as keeper_update
from waitress import update
import sqlite3,json,random,re,unicodedata
from pathlib import Path
DB=Path(__file__).with_name('swiat_npc.sqlite3')
ATTR='WW US S Wt I Zw Zr Int SW Ogd'.split()
def create():
 r=random.SystemRandom(); a={k:20+r.randint(1,10)+r.randint(1,10) for k in ATTR}
 a['Ogd']+=5; a['Int']+=5
 return dict(name=r.choice(['Albrecht','Konrad','Gerhard','Dietrich']),race='Człowiek',gender='m',job='Sołtys',age=r.randint(56,72),a=a,initial=a.copy(),sk={'Charyzma':10,'Intuicja':5,'Percepcja':5,'Dowodzenie':10},hp=a['S']//10+2*(a['Wt']//10)+a['SW']//10,xp=0,spent=0,fate=0,fortune=0,hero=0,resolve=0,armor=0,money=24,corrupt=0,gear='Płaszcz z kapturem, tunika, nóż, sakiewka',history=r.choice(['Dawniej przewoził towary na Reiku.','Przez lata pracował jako cieśla.','Przed objęciem urzędu służył w straży.']),goal='Odnaleźć Mateusza i chronić mieszkańców',fear=r.randint(35,65),trust=35,clock=0,location='karczma',memory=[],met=False)
RELATIONS=[
 ('brat','Mateusz jest moim młodszym bratem. Obiecałem matce, że będę się nim opiekował.'),
 ('przyjaciel','Mateusz jest moim przyjacielem od dzieciństwa. Nie raz wyciągał mnie z kłopotów.'),
 ('szwagier','Mateusz jest mężem mojej siostry. Nie mogę zostawić jej samej w tej niepewności.'),
 ('dłużnik wdzięczności','Mateusz uratował mi życie podczas powodzi. Mam wobec niego dług, którego nie spłacę monetami.'),
 ('współpracownik','Znam Mateusza z pracy na rzecz wioski. To uczciwy człowiek, a jako sołtys odpowiadam za bezpieczeństwo mieszkańców.')]
def quest(n):
 if 'quest' not in n:
  r=random.SystemRandom(); rel,reason=r.choice(RELATIONS)
  n['quest']={'relation':rel,'reason':reason,'reward':r.choice([18,24,30,36]),'found':False,'topic':'','asks':0}
 return n['quest']
def normalize(t):
 return ''.join(c for c in unicodedata.normalize('NFD',t.lower().replace('ł','l')) if not unicodedata.combining(c))
def topics(t):
 patterns={'reason':r'dlaczego|czemu|po co|zalezy|relacj|pokrew|rodzin|kim (jest|byl)|skad (znasz|go znasz)|co (cie|was) laczy|znacie sie', 'reward':r'nagrod|zapl|wynagrod|ile (dasz|dostan|plac|ofer)|pens|szyling|pieniad|zarob|co (z tego|otrzym|dostan)', 'danger':r'niebezp|trudnos|zagroz|ryzyk|czego (sie |mam |mamy )?(bac|obawi|spodziew)|co (nam|mi) grozi|uwazac|potwor|bron|przygotow|zabrac|czy.*bezpiecz', 'where':r'gdzie|dokad|ktoredy|jak (dotrz|dojsc|traf|daleko)|drog|kierun|map', 'clue':r'mateusz|grabar|latar|slad|dzwon|kaplic|cmentar|zagin|ostatni'}
 return [k for k,v in patterns.items() if re.search(v,t)]
def answer(n,utter):
 q=quest(n); t=normalize(utter); keys=topics(t)
 if len(keys)>1 and 'clue' in keys: keys.remove('clue')
 if re.search(r'^(a )?(ile|dlaczego|gdzie|jakie|a co jeszcze)[?!. ]*$',t) and q['topic']: keys=topics(t) or [q['topic']]
 if q['found'] and keys: return 'Mateusz został odnaleziony. '+q['reason']+' Dziękuję za sprowadzenie go z krypty.'
 answers={'reason':q['reason'],'reward':f'Za odnalezienie Mateusza zapłacę {q["reward"]} pensów łącznie, nie każdemu z osobna. Tyle mogę obiecać z sakiewki i wiejskiej kasy.', 'where':'Wyjdź z karczmy, idź na północ do wioski, a potem jeszcze raz na północ. Ruiny spalonej kaplicy stoją przy cmentarzu. Zbadaj błoto i zejście do krypty.', 'danger':'Uważaj na śliskie kamienie i rozpadające się mury. W krypcie jest ciemno; przyda się światło i broń. Ktoś mógł zaciągnąć tam Mateusza, ale nie widziałem sprawcy. Nie wiem, co kryje się pod ziemią.', 'clue':'Trzy noce temu Mateusz poszedł obejrzeć rozkopany grób. Rankiem znalazłem jego latarnię przy murze i ślad ciągniętego ciężaru. Usłyszałem też dzwon spod ziemi.'}
 if keys:
  q['topic']=keys[-1];q['asks']+=1;return ' '.join(answers[k] for k in keys)
 return None
def process(req):
 seed=req['campaign']; step=req['step']; op=req['op']; utter=req.get('text','')
 if not isinstance(seed,int) or not isinstance(step,int) or not 0<=step<=1000000 or op not in ('intro','tick','talk','rescue','waitress','innkeeper','catsearch','observe','dialog','defeat') or not isinstance(utter,str) or len(utter)>2000: raise ValueError()
 with sqlite3.connect(DB,timeout=10) as db:
  db.execute('CREATE TABLE IF NOT EXISTS npc (campaign INTEGER, id TEXT, data TEXT, PRIMARY KEY(campaign,id))'); db.execute('BEGIN IMMEDIATE')
  row=db.execute('SELECT data FROM npc WHERE campaign=? AND id=?',(seed,'elder')).fetchone(); n=json.loads(row[0]) if row else create()
  q=quest(n); elapsed=max(0,step-n['clock']); n['xp']+=elapsed*2
  for i in range(n['clock']+1,step+1):
   phase=i%12; n['location']='karczma' if phase<4 else 'wioska' if phase<9 else 'dom'; n['fear']=min(95,n['fear']+1) if phase==8 and req.get('stage',0)<3 else max(10,n['fear']-1) if phase==0 else n['fear']
  while n['xp']>=25:
   n['xp']-=25;n['spent']+=25; k=min(n['sk'],key=n['sk'].get);n['sk'][k]+=1
  n['clock']=max(step,n['clock']); reply=''; here=req.get('location')==n['location'] and (n['location']!='karczma' or req.get('room')=='table') and not n.get('hidden',False) and n.get('hp',0)>0
  dialog={}; target=req.get('target'); speaker=str(req.get('hero_id') or req.get('speaker',''))[:100]
  if op in ('dialog','talk','waitress','innkeeper'):
   target=target if op=='dialog' else {'talk':'elder','waitress':'waitress','innkeeper':'innkeeper'}[op]
   if not row: db.execute('INSERT OR REPLACE INTO npc VALUES (?,?,?)',(seed,'elder',json.dumps(n)))
   if target not in ('elder','waitress','innkeeper'): raise ValueError('Unknown NPC')
   if target=='elder': actor=n; present=here
   else:
    if target=='waitress': update(db,seed,step,'observe',req,n,q,'',here,normalize)
    else: keeper_update(db,seed,step,'observe',req,normalize)
    actor=json.loads(db.execute('SELECT data FROM npc WHERE campaign=? AND id=?',(seed,target)).fetchone()[0]); present=req.get('location')=='karczma' and req.get('room')==('counter' if target=='innkeeper' else actor.get('room')) and not actor.get('hidden',False)
   if actor.get('hp',0)<=0: present=False
   t=normalize(utter); vulgar=bool(re.search(r'\b(kurw\w*|chuj\w*|huj\w*|jeb\w*|pierd\w*|spier\w*|wypier\w*|skurw\w*|suk[ao]|gown\w*|dupa|dupe|cholera|fuck\w*|shit\w*)\b',t)); insult=vulgar or bool(re.search(r'\b(idiot\w*|glupi\w*|kretyn\w*|debil\w*|obrazam|pluje|policzkuj\w*|groze|klamc\w*|popycham|uderzam|zabije)\b',t)); bye=bool(re.search(r'dziekuje za rozmowe|do\s*widzenia|zegnaj',t)) or vulgar
   relations=actor.setdefault('relations',{}); friendliness=relations.get(speaker,35)
   if present and insult: friendliness=max(0,friendliness-12)
   elif present and re.search(r'\b(przepraszam|dziekuje|pomoge)\b',t): friendliness=min(100,friendliness+5)
   relations[speaker]=friendliness
   dialog={'dialog':target,'dialog_status':'closed','dialog_name':actor['job']}
   if not present: dialog['notice']='Nie widzisz tutaj tej postaci.'; op='observe'
   elif friendliness<15 and (not bye or insult):
    dialog['attack']={'name':actor['name']+' – '+actor['job'],'hp':actor['hp'],'ww':actor['a']['WW'],'wt':actor['a']['Wt']//10,'adv':0,'npc_id':target}; dialog['notice']=actor['job']+' rzuca się na ciebie!'; op='observe'
   elif bye: dialog['notice']=actor['job']+' kończy rozmowę.'; op='observe'
   elif friendliness<=25: dialog['notice']=actor['job']+' odmawia rozmowy.'; op='observe'
   else: dialog['dialog_status']='open'; op={'elder':'talk','waitress':'waitress','innkeeper':'innkeeper'}[target]
   if target!='elder': db.execute('INSERT OR REPLACE INTO npc VALUES (?,?,?)',(seed,target,json.dumps(actor,ensure_ascii=False)))
  if op=='defeat':
   target=req.get('target')
   if target=='elder': n['hp']=0; n['hidden']=True; here=False
   elif target in ('waitress','innkeeper'):
    rr=db.execute('SELECT data FROM npc WHERE campaign=? AND id=?',(seed,target)).fetchone()
    if rr:
     a=json.loads(rr[0]); a['hp']=0; a['hidden']=True; db.execute('UPDATE npc SET data=? WHERE campaign=? AND id=?',(json.dumps(a),seed,target))
  if op=='rescue':
   if req.get('stage')!=2: raise ValueError('Invalid rescue stage')
   q['found']=True; n['goal']='Chronić mieszkańców'; reply='Mateusz został odnaleziony.'
  elif op=='intro':
   if not n['met'] and here:
    n['met']=True; reply=f'Nazywam się {n["name"]}. Trzy noce temu grabarz Mateusz poszedł na cmentarz. Mówił, że ktoś rozkopał grób przy spalonej kaplicy. Rankiem znalazłem jego latarnię przy murze. W błocie był ślad ciągniętego ciężaru. Wtedy usłyszałem trzy uderzenia dzwonu spod ziemi. Proszę o pomoc, nim zapadnie noc.'
  elif op=='talk':
   if not here: reply='';
   else:
    t=utter.lower(); n['met']=True; detailed=answer(n,utter)
    if any(x in t for x in ['groż','groz','zabij','kłam','klam']): n['trust']=max(0,n['trust']-12); reply='Nie życzę sobie takich słów. Zostaw mnie w spokoju.'
    elif detailed: reply=detailed
    elif any(x in t for x in ['pomog','pomoż','pomoc','obiec']): n['trust']=min(100,n['trust']+8);reply='Dziękuję. Ludzie tutaj potrzebują nadziei.'
    elif n['trust']<20: reply='Nie mam ci nic więcej do powiedzenia.'
    elif any(x in t for x in ['histori','przeszło','kim jeste','życie','zycie']): reply=n['history'].replace('Dawniej przewoził','Dawniej przewoziłem').replace('pracował','pracowałem').replace('służył','służyłem');
    elif any(x in t for x in ['imię','imie','nazyw']): reply='Nazywam się '+n['name']+'.'
    elif any(x in t for x in ['zapłat','nagrod','pieni','złot']): reply='Mogę zaoferować zapłatę z własnej sakiewki, ale najpierw odnajdźmy grabarza.'
    elif any(x in t for x in ['dzwon','kaplic','cmentar','drog','gdzie']): reply='Idź na północ przez wioskę. Za nią stoi spalona kaplica. Tam słyszałem dzwon.'
    elif any(x in t for x in ['mateusz','grabar','latar','ślad','slad']): reply='Mateusz nie wrócił z cmentarza. Znalazłem jego latarnię i ślady w błocie.'
    else: reply='Nie wiem, co odpowiedzieć. Najbardziej martwi mnie los Mateusza.'
    n['memory']=(n['memory']+[{'step':step,'speaker':str(req.get('speaker',''))[:100],'text':utter,'reply':reply}])[-200:]
  db.execute('INSERT OR REPLACE INTO npc VALUES (?,?,?)',(seed,'elder',json.dumps(n,ensure_ascii=False)))
  extra=update(db,seed,step,op,req,n,q,reply,here,normalize)
  extra.update(keeper_update(db,seed,step,op if op!='waitress' or extra.get('waitress_visible') else 'observe',req,normalize))
  visible=[]
  if here: visible.append('Sołtys' if n['met'] else 'Zakapturzony starszy mężczyzna')
  if extra.pop('waitress_visible',False): visible.append('Kelnerka')
  if req.get('location')=='karczma' and req.get('room')=='counter':
   k=json.loads(db.execute('SELECT data FROM npc WHERE campaign=? AND id=?',(seed,'innkeeper')).fetchone()[0])
   if not k.get('hidden') and k.get('hp',0)>0: visible.append('Karczmarz')
  if req.get('location')=='karczma' and req.get('room')=='guests': visible.append('Goście karczmy')
  return {**extra,**dialog,'visible':visible,'reply':reply,'present':here,'name':n['name'] if here and n['met'] else None,'quiet':True, **({'reward':q['reward']} if op=='rescue' else {})}
