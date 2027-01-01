"""Saving small files safely, for comments.py, versions.py and build_viewer.py: one writer at a time, dated copies of the library, and fingerprints of model files."""
import hashlib, json, os, tempfile, time, threading
from pathlib import Path
CACHE = Path(tempfile.gettempdir()) / "model_viewer_cache"; COPIES = 100

def swap(f, data):
    """put data in place of f in one step, so a reader never sees half a file"""
    t = f.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp"); t.write_bytes(data)
    for i in range(50):
        try: t.replace(f); return
        except PermissionError:                    # Dropbox or a reader has it for a moment
            if i == 49: t.unlink(missing_ok=True); raise
            time.sleep(.1)

def change(f, load, fn, save):
    """d = load(), fn(d) changes it, and save(d) gives the bytes to write, with one writer at a time. If fn raises, the file stays as it was"""
    lock = f.with_suffix(".lock")
    for i in range(100):
        try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - lock.stat().st_mtime > 20: lock.unlink()
            except OSError: pass
            time.sleep(.1)
    else: raise RuntimeError(f"{f.name} is locked by another program")
    try: d = load(); r = fn(d); swap(f, save(d)); return r
    finally: lock.unlink(missing_ok=True)

def copies(lib): return sorted((lib.parent / "library_backups").glob(f"{lib.stem}-[0-9]*.json"))

def keep_copy(lib):
    """a dated copy of the library beside it, unless the newest copy is the same. Only the newest 100 stay"""
    data = lib.read_bytes(); old = copies(lib)
    if old and old[-1].read_bytes() == data: return None
    d = lib.parent / "library_backups"; d.mkdir(exist_ok=True); f = d / f"{lib.stem}-{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() // 1000 % 10**6:06}.json"; swap(f, data)
    for x in copies(lib)[:-COPIES]: x.unlink(missing_ok=True)
    return f

def fingerprints(files):
    """SHA-256 of each file's content. A file is read again only if its size or time changed"""
    book = CACHE / "fingerprints.json"; out = {}; new = False
    try: known = json.loads(book.read_text(encoding="utf-8"))
    except (OSError, ValueError): known = {}
    for f in dict.fromkeys(Path(f).resolve() for f in files):
        s = f.stat(); was = known.get(str(f))
        if not was or was[:2] != [s.st_size, s.st_mtime_ns]:
            h = hashlib.sha256()
            with f.open("rb") as o:
                while b := o.read(1 << 22): h.update(b)
            was = known[str(f)] = [s.st_size, s.st_mtime_ns, h.hexdigest()]
            new = True
        out[f] = was[2]
    if new:
        try: CACHE.mkdir(parents=True, exist_ok=True); swap(book, json.dumps(known).encode())
        except OSError: pass                       # only a shortcut: next time it reads the files again
    return out

def only_one(f):
    """wait until no other program holds f, then hold it until this program ends, however it ends"""
    o = open(f, "a+b"); said = False
    while True:
        try:
            if os.name == "nt": import msvcrt; o.seek(0); msvcrt.locking(o.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(o, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return o
        except OSError:
            if not said: print("waiting for another build of this page to finish", flush=True); said = True
            time.sleep(.3)
