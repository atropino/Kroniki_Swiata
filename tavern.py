import re
PRICES={'piwo':1,'wino':2,'wódka':5,'potrawka z trola':7,'potrawka z dzika':12,'eliksir':12}
STOCK={'piwo':40,'wino':20,'wódka':30,'potrawka z trola':15,'potrawka z dzika':10,'eliksir':8}
MENU='Piwo kosztuje jeden pens, wino dwa pensy, gorzałka pięć pensów, potrawka z trola siedem pensów, a potrawka z dzika dwanaście pensów.'
SPIRITS=r'wodk\w*|gorza[lł]\w*|okowit\w*|gorzalcz\w*|siwuch\w*|przepalank\w*|gorzelin\w*|akwa ?wit\w*|aqua ?vitae|wodcz\w*|palonk\w*|samogon\w*|bimber|bimbr\w*|gorzk\w* wod\w*'
PATTERNS={'potrawka z trola':r'troll?\w*','potrawka z dzika':r'dzik\w*','piwo':r'piw\w*','wino':r'win(?:o|a|em|ie|u|om|ami)?','wódka':SPIRITS,'eliksir':r'eliksir\w*|mikstur\w*'}
NUM={'jeden':1,'jedna':1,'jedno':1,'dwa':2,'dwie':2,'trzy':3,'cztery':4,'piec':5,'szesc':6,'siedem':7,'osiem':8,'dziewiec':9,'dziesiec':10}
def items_in(t): return [k for k,p in PATTERNS.items() if re.search(r'\b(?:'+p+r')\b',t)]
def order(t): return bool(re.search(r'\b(?:kup\w*|popros\w*|podaj\w*|zamaw\w*|wezme|daj|przynies\w*|chce)\b',t)) and not re.search(r'ile koszt|jaka cena|czy (?:masz|macie|jest)',t)
def service(n,req,t,waitress=False):
 for k,v in STOCK.items(): n['stock'].setdefault(k,v)
 found=items_in(t); allowed=[k for k in found if not waitress or k!='eliksir']
 if order(t):
  if len(allowed)>1: return 'Proszę zamawiać po jednym rodzaju potrawy lub napoju.',None
  if not allowed: return MENU,None
  item=allowed[0]; m=re.search(r'(?<!\w)-?\d+\b',t); count=int(m.group()) if m else next((NUM[x] for x in t.split() if x in NUM),1)
  cost=PRICES[item]*count
  if not 1<=count<=99 or n['stock'][item]<count: return 'Nie mam tylu porcji na sprzedaż.',None
  if req.get('money',0)<cost: return 'Nie wystarczy ci pieniędzy.',None
  n['stock'][item]-=count;n['money']+=cost
  unit='pens' if cost==1 else 'pensy' if cost%10 in (2,3,4) and cost%100 not in (12,13,14) else 'pensów'
  return f'Proszę. Należność: {cost} {unit}.',{'item':item,'count':count,'cost':cost}
 return MENU+((' Eliksir leczniczy kosztuje dwanaście pensów i leczy od jednej do dwudziestu ran.') if not waitress else ''),None
