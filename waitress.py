from tavern import MENU
import random,re,json

def create():
 r=random.SystemRandom(); a={k:20+r.randint(1,10)+r.randint(1,10) for k in 'WW US S Wt I Zw Zr Int SW Ogd'.split()}; a['I']+=5; a['Ogd']+=5
 return dict(name=r.choice(['Marta','Greta','Elsa','Hilda']),race='Człowiek',gender='f',age=r.randint(25,39),job='Kelnerka',a=a,initial=a.copy(),sk={'Percepcja':10,'Skradanie':10,'Charyzma':5,'Dowodzenie':10},hp=a['S']//10+2*(a['Wt']//10)+a['SW']//10,xp=0,spent=0,gear='Fartuch, suknia, ukryty sztylet',money=30,history=r.choice(['Dawniej tropiła zbiegów na trakcie.','Wychowała się w rodzinie najemników.']),goal='Przejąć zlecenie odnalezienia grabarza',group={'role':'przywódczyni łowców nagród','status':'obserwacja'},memory=[],clock=0,attempts=0,blocked=False,noticed=False,location='karczma')

def update(db,seed,step,op,req,elder,quest,reply,here,normalize):
 row=db.execute('SELECT data FROM npc WHERE campaign=? AND id=?',(seed,'waitress')).fetchone(); w=json.loads(row[0]) if row else create(); events=[]; speech=''; t=normalize(req.get('text','')); room=req.get('room',''); nearby=False; elapsed=max(0,step-w['clock']); w['xp']+=elapsed*2; w['clock']=max(step,w['clock'])
 while w['xp']>=25:
  w['xp']-=25; w['spent']+=25; k=min(w['sk'],key=w['sk'].get); w['sk'][k]+=1
 w.setdefault('room','table'); w.setdefault('service_phase',0)
 if elapsed: w['service_phase']=(w['service_phase']+elapsed)%2
 old=w['room']; inside=req.get('location')=='karczma'
 w['location']='karczma'; w['room']=('counter' if w['service_phase'] or not inside else room)
 if elapsed and inside and old!=w['room']:
  if w['room']==room: events.append('Kelnerka wraca z szynkwasu z tacą.')
  elif old==room: events.append('Kelnerka odchodzi w stronę szynkwasu.')
 nearby=inside and w['room']==room and not w.get('hidden',False)
 if op=='rescue' or quest['found']: w['group']['status']='zlecenie zakończone'
 elif w['memory'] and not nearby and elapsed: w['group']['status']='przygotowanie przejęcia'
 if op=='waitress' and nearby:
  if re.search(r'odej|odsun|zostaw|prywat|przestan|nie podsluch',t):
   w['blocked']=True; w['room']='counter'; w['service_phase']=1; speech='Oczywiście. Zostawię was w spokoju.'; events.append('Kelnerka zabiera dzbanek i odchodzi w stronę szynkwasu.')
  elif re.search(r'obserw|przygl|podsluch|sledz|podejrz',t):
   events.append('Kelnerka zbyt długo wyciera sąsiedni stół. Co chwilę zerka w stronę rozmówcy.'); w['noticed']=True
  elif re.search(r'imie|nazyw|kim jestes',t): speech='Mam na imię '+w['name']+'. Obsługuję gości.'
  elif re.search(r'(?:co\s+(?:macie|masz|jest)\s+do\s+jedzenia|cos\s+do\s+jedzenia|co\s+podajecie\s+do\s+jedzenia)',t):
   speech='Do jedzenia mamy potrawkę z trola za siedem pensów oraz potrawkę z dzika za dwanaście pensów. Do picia piwo za jeden pens, wino za dwa pensy i gorzałkę za pięć pensów.'
  else: speech=MENU
 elif op=='waitress': events.append('Nie widzisz tu kelnerki.')
 if nearby and here and reply and op in ('intro','talk') and not quest['found']:
  w['attempts']+=1
  if w['blocked']:
   if w['attempts']%3==0: w['blocked']=False; events.append('Kelnerka wraca do sąsiedniego stołu z tacą.')
  else:
   chance=min(85,w['a']['I']+w['sk']['Percepcja']); heard=op=='intro' or random.randrange(100)<chance
   if heard: w['memory'].append({'step':step,'heard':reply}); w['group']['status']='zbieranie informacji'; w['memory']=w['memory'][-200:]
   if w['attempts']==1: events.append('Kelnerka podchodzi z dzbankiem. Zatrzymuje się przy stole nieco dłużej, niż wymaga tego obsługa.'); speech='Dolać piwa?'
   elif w['attempts']%3==0: events.append('Przy sąsiednim stole kelnerka powoli zbiera puste kufle.')
 db.execute('INSERT OR REPLACE INTO npc VALUES (?,?,?)',(seed,'waitress',json.dumps(w,ensure_ascii=False)))
 return {'events':events,'waitress_reply':speech,'waitress_visible':inside and w['room']==room and not w.get('hidden',False)}
