import json
import os
import re
import tempfile
from pathlib import Path

DEFAULT = Path(__file__).with_name("dictionary.json")
def user_dictionary():
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "TRxYZ-TTS" / "dictionary.json"

def read_rules(path):
    rules = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(rules, dict) or any(not isinstance(k,str) or not k.strip() or len(k)>200 or not isinstance(v,str) or not v.strip() or len(v)>500 for k,v in rules.items()):
        raise ValueError("Geçersiz telaffuz sözlüğü")
    return rules

def rules_for(path=None):
    rules=read_rules(DEFAULT)
    path=Path(path) if path is not None else user_dictionary()
    if path.exists():
        rules.update(read_rules(path))
    return rules

def save_rules(rules, path=None):
    path=Path(path) if path is not None else user_dictionary()
    if not isinstance(rules,dict) or any(not isinstance(k,str) or not k.strip() or len(k)>200 or not isinstance(v,str) or not v.strip() or len(v)>500 for k,v in rules.items()):
        raise ValueError("Geçersiz telaffuz sözlüğü")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            json.dump(rules,out,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def normalize(text, dictionary=None):
    rules=rules_for(dictionary)
    if not rules: return text
    pattern=r"(?<!\w)(?:"+"|".join(re.escape(k) for k in sorted(rules,key=len,reverse=True))+r")(?!\w)"
    # Preserve URLs and email addresses; apply dictionary only to surrounding prose.
    protected=r"(?i:https?://[^\s]+|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,})"
    combined=protected+"|("+pattern+")"
    return re.sub(combined,lambda m:rules[m.group()] if m.group(1) is not None else m.group(),text)
