import re
def clean(s):
    return re.sub(r'[，。]|(?<!\d)[,.]|[,.](?!\d)','',s).replace('?','？').strip()
def plain(x):
    if isinstance(x,list):return [plain(y) for y in x]
    return clean(x) if isinstance(x,str) else x
