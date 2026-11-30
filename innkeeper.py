from tavern import service, order, MENU
import json,random,re

def update(db,seed,step,op,req,normalize):
 row=db.execute('SELECT data FROM npc WHERE campaign=? AND id=?',(seed,'innkeeper')).fetchone()
 if row: n=json.loads(row[0])
 else:
  r=random.SystemRandom(); a={k:20+r.randint(1,10)+r.randint(1,10) for k in 'WW US S Wt I Zw Zr Int SW Ogd'.split()}
  n=dict(name=r.choice(['Otto','Bruno','Heinrich','Fritz']),race='Człowiek',gender='m',age=r.randint(40,65),job='Karczmarz',a=a,hp=a['S']//10+2*(a['Wt']//10)+a['SW']//10,sk={'Targowanie':10,'Charyzma':10,'Percepcja':5},xp=0,clock=0,history='Dawniej pracował jako piwowar.',cat=r.choice(['Mruczek','Kminek','Kocur','Popiół']),quest='hidden',stock={'eliksir':8,'piwo':40,'wódka':30,'wino':20},money=100,memory=[])
 n['stock'].setdefault('wino',20);n['xp']+=max(0,step-n['clock'])*2;n['clock']=max(step,n['clock']); reply=''; events=[]; grant=None;t=normalize(req.get('text','')); here=req.get('location')=='karczma' and req.get('room') not in ('upper','outside');
 if op=='catsearch' and here and req.get('room')=='stairs' and n['quest']=='offered':
  n['quest']='found';events.append('Za skrzynią pod schodami dostrzegasz wystraszonego kota. Pozwala się podnieść. Możesz zanieść go karczmarzowi.')
 elif op=='waitress' and req.get('location')=='karczma' and order(t):
  reply_unused,grant=service(n,req,t,True)
  return_waitress=reply_unused
 elif op=='innkeeper':
  if not here or req.get('room')!='counter': events.append('Karczmarz stoi za szynkwasem. Musisz do niego podejść.')
  elif re.search(r'oddaj|odnos|przynos|zanos|zwracam|oddac',t) and 'kot' in t:
   if n['quest']=='found': n['quest']='done';grant={'item':'eliksir','count':3,'cost':0};reply='Na Sigmara! Mój kochany '+n['cat']+'! Dziękuję! Oto trzy eliksiry, tak jak obiecałem.';events.append('Karczmarz przytula kota, a po policzkach płyną mu łzy radości.')
   elif n['quest']=='done': reply='Mój kot jest już bezpieczny. Dziękuję jeszcze raz.'
   else: reply='Nie widzę mojego kota. Proszę, znajdź go.'
  elif order(t): reply,grant=service(n,req,t)
  elif re.search(r'problem|martwi|trapi|klopot|pomoc|stalo|zagin|kot|nagrod',t):
   if n['quest']=='hidden': n['quest']='offered';events.append('Karczmarz odkłada kufel. Broda zaczyna mu drżeć, a po policzkach płyną łzy.');reply='Mój ukochany kot, '+n['cat']+', zaginął! Jeśli go odnajdziesz i przyniesiesz, dam ci trzy eliksiry lecznicze. Za darmo, przysięgam!'
   elif n['quest']=='done': reply='Dzięki tobie mój kot znów jest ze mną.'
   elif n['quest']=='found': reply='Przynieś mi go, proszę!'
   else: reply='Ostatnio widziałem go przy schodach. Obiecałem trzy eliksiry za jego powrót.'
  elif re.search(r'imie|nazyw',t): reply='Nazywam się '+n['name']+'.'
  else: reply,grant=service(n,req,t)
  n['memory']=(n['memory']+[{'text':t,'reply':reply}])[-100:]
 db.execute('INSERT OR REPLACE INTO npc VALUES (?,?,?)',(seed,'innkeeper',json.dumps(n,ensure_ascii=False)))
 return {'keeper_reply':reply,'keeper_events':events,'grant':grant,**({'waitress_reply':return_waitress} if 'return_waitress' in locals() else {})}
