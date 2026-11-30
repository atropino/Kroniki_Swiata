"""Transactional updater for trusted, locally supplied release packages."""
import hashlib, json, os, shutil, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORE = {'START.bat','aktualizator.py'}

def version(s):
    parts = tuple(map(int,s.strip().split('.')))
    if len(parts)!=3 or min(parts)<0: raise ValueError('Nieprawidlowy numer wersji')
    return parts

def digest(data): return hashlib.sha256(data).hexdigest()

def run(root=ROOT):
    inbox=root/'updt'; inbox.mkdir(exist_ok=True)
    entries=list(inbox.iterdir())
    if not entries: return
    if len(entries)!=1 or not entries[0].is_file() or entries[0].suffix.lower()!='.zip':
        raise ValueError('W updt pozostaw dokladnie jedno archiwum ZIP aktualizacji.')
    archive=entries[0]
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(n.lower() for n in names)): raise ValueError('Powtorzone nazwy w ZIP')
        m=json.loads(z.read('UPDATE.json'))
        if m['format']!=1: raise ValueError('Nieobslugiwany format aktualizacji')
        current=(root/'VERSION.txt').read_text().strip()
        if version(m['version'])<=version(current): raise ValueError('Pakiet nie jest nowszy od zainstalowanej wersji')
        if m['base']!=current: raise ValueError('Wymagana wersja bazowa: '+m['base'])
        files=m['files']; remove=m.get('remove',[])
        if set(names)!=set(files)|{'UPDATE.json'}: raise ValueError('Nieoczekiwane pliki w ZIP')
        if len(set(remove))!=len(remove) or set(remove)&set(files): raise ValueError('Konflikt manifestu')
        import re
        allowed=re.compile(r'(?:Kroniki_v[0-9_]+\.html|[a-zA-Z0-9_]+\.py|Instrukcja(?:_Portable)?\.txt|HISTORIA_ZMIAN\.md|VERSION\.txt)\Z')
        for name in list(files)+remove:
            if not allowed.fullmatch(name) or name in CORE or name.lower()=='aktualizator.py': raise ValueError('Niedozwolony plik: '+name)
            if (root/name).is_symlink(): raise ValueError('Dowiazanie zamiast pliku: '+name)
        if not {'VERSION.txt','serwer.py','HISTORIA_ZMIAN.md'}<=set(files): raise ValueError('Niepelny pakiet')
        if sum(i.file_size for i in z.infolist())>100_000_000: raise ValueError('Pakiet zbyt duzy')
        payload={n:z.read(n) for n in files}
        for n,b in payload.items():
            if digest(b)!=files[n]: raise ValueError('Bledna suma kontrolna: '+n)
            if n.endswith('.py'): compile(b,n,'exec')
        if payload['VERSION.txt'].decode().strip()!=m['version']: raise ValueError('Niezgodna wersja')
    backup=Path(tempfile.mkdtemp(prefix='backup_',dir=root))
    touched=list(files)+remove; existed=set(); applied=[]
    try:
        for n in touched:
            if (root/n).exists(): shutil.copy2(root/n,backup/n); existed.add(n)
        for n,b in payload.items():
            tmp=backup/(n+'.new'); tmp.write_bytes(b); os.replace(tmp,root/n); applied.append(n)
        for n in remove:
            if (root/n).exists(): (root/n).unlink(); applied.append(n)
        archive.unlink()
    except Exception:
        for n in reversed(applied):
            if n in existed: shutil.copy2(backup/n,root/n)
            else: (root/n).unlink(missing_ok=True)
        raise
    print('Aktualizacja zakonczona pomyslnie: '+m['version'])
    print('Kopia poprzednich plikow: '+backup.name)

if __name__=='__main__':
    try: run()
    except Exception as e:
        msg=f'BLAD aktualizacji: {e}\nGra nie zostanie uruchomiona. Sprawdz pakiet, wersje bazowa, wolne miejsce i uprawnienia. Zamknij gre przed ponowna proba. ZIP pozostaje w updt.'
        print(msg)
        try: (ROOT/'aktualizacja_blad.log').write_text(msg,encoding='utf-8')
        except OSError: pass
        sys.exit(1)
