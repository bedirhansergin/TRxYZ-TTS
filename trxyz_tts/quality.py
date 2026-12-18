import re
import wave

def words(text):
    return re.findall(r"[^\W_]+",text.lower(),re.UNICODE)

def word_error_rate(expected,actual):
    a,b=words(expected),words(actual)
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        cur=[i]
        for j,y in enumerate(b,1):
            cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
        prev=cur
    return prev[-1]/max(1,len(a))

def check_wav(path):
    with wave.open(str(path),"rb") as w:
        frames,rate=w.getnframes(),w.getframerate()
        if frames<=0 or rate<=0:raise ValueError("Empty audio")
        return {"frames":frames,"sample_rate":rate,"seconds":frames/rate,"channels":w.getnchannels()}
