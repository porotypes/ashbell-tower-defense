"""只读抽样：仅抓公开目录页的作品名、链接、页面位置和汇总，不下载游戏或评论。
用法：python3 capture-browser-index.py 新建的输出目录名
Python 3.11+；无第三方包。没有权限或结构变化的页会报错列出，不能当作空页。
"""
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlparse
import csv, json, re, sys, time
K='https://www.kongregate.com/en/tower-defense-games'
I='https://itch.io/games/'
URLS=[K+('' if i==1 else f'?page={i}') for i in range(1,9)]+[
    I+k+'html5/tag-tower-defense' for k in ('','top-rated/','newest/','top-sellers/','new-and-popular/')]
class Itch(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.g=None
    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        d=dict(attrs)
        m=re.fullmatch(r'game:(\d+):title',d.get('data-label',''))
        if m:self.g=[m[1],d['href'],'']
    def handle_data(self,d):
        if self.g:self.g[2]+=d
    def handle_endtag(self,tag):
        if tag=='a' and self.g:
            self.rows.append(self.g)
            self.g=None
def collect(url):
    with urlopen(url,timeout=25) as f:
        if f.geturl()!=url:raise RuntimeError('redirect: '+f.geturl())
        h=f.read().decode()
    if url.startswith(K):
        graph=json.loads(re.search(r'<script[^>]*ld\+json[^>]*>(.*?)</script>',h,re.S)[1])['@graph']
        items=next(x for x in graph if x['@type']=='ItemList')['itemListElement']
        result=[(x['item']['url'].lower(),x['item']['url'],x['item']['name']) for x in items]
    else:
        p=Itch();p.feed(h);result=p.rows
    if not result: raise RuntimeError('no recognized items')
    return result
def export(folder):
    out=Path(folder);out.mkdir(exist_ok=False)
    items={}; audit=[]; hits=Counter()
    for i,url in enumerate(URLS,1):
        page=f"P{i:02}";n=0;err=''
        try:
            rows=collect(url)
            for j,(key,link,name) in enumerate(rows,1):
                host=urlparse(link)
                kind='Kongregate' if url.startswith(K) else 'itch.io'
                if host.scheme!='https' or not ((kind=='Kongregate' and host.netloc=='www.kongregate.com' and host.path.startswith('/en/games/')) or (kind=='itch.io' and host.netloc.endswith('.itch.io'))):
                    raise RuntimeError('foreign link')
                name=' '.join(name.split())
                if name.startswith(('=','+','-','@')):name="'"+name
                if key not in items:items[key]=[kind,name,link,key if kind=='itch.io' else '',[]]
                items[key][-1].append(f'{page}:{j}')
                hits[kind]+=1;n+=1
        except Exception as e: err=str(e)[:136]
        audit.append([page,url,n,err])
        print(*audit[-1],flush=True)
        time.sleep(1.1)
    with (out/'browser-index.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['portal','title','game_url','itch_game_id','source_page_and_local_position'])
        for *vals,src in items.values():w.writerow([*vals,';'.join(src)])
    with (out/'browser-pages.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['page_id','listing_url','observed_entries','error']);w.writerows(audit)
    print('raw',dict(hits),'distinct',dict(Counter(r[0] for r in items.values())))
if __name__=='__main__':export(sys.argv[1])

