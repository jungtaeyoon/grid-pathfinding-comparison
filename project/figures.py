"""Dependency-free SVG figures; report.html can also export each figure as PNG."""
from html import escape
from pathlib import Path

ALGS=['BFS','Dijkstra','AStar']
COLORS=['#27679c','#c67b20','#087765']
KINDS=[('open','Open'),('random20','Random 20%'),('random35','Random 35%'),('detour','Detour')]

def label(x,y,s,size=15,anchor='start',color='#203447'):
    return f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{escape(str(s))}</text>'

def rect(x,y,w,h,c):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'

def save(path,w,h,parts):
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="sans-serif">'+rect(0,0,w,h,'white')+''.join(parts)+'</svg>',encoding='utf8')

def charts(out,rows):
    for field,title,unit in [('time_ms','Search time','ms'),('expanded','Processed cells','cells')]:
        parts=[label(30,38,title,26),label(30,64,'Mean per map; equal weight per map. Separate scales per panel.  Dash = no maps.',14)]
        for a,alg in enumerate(ALGS):
            parts.extend([rect(32+145*a,83,18,12,COLORS[a]), label(56+145*a,95,'A*' if a==2 else alg)])
        for reach in (1,0):
            y=121+250*(1-reach)
            parts.append(label(30,y+13,'Route found' if reach else 'No route',19))
            for k,(kind,name) in enumerate(KINDS):
                x=42+240*k
                data={(r['size'],r['algorithm']):r for r in rows if r['kind']==kind and r['reachable']==reach}
                parts.append(label(x,y+41,name))
                if not data:
                    parts.append(label(x+94,y+131,'—',22));continue
                mx=max(r[field] for r in data.values()) or 1
                parts+=[label(x,y+65,f'Max {mx:.3g} {unit}',12),rect(x,y+80,203,1,'#cbd5df'),rect(x,y+189,203,1,'#718295')]
                for j,n in enumerate((50,100,200)):
                    xx=x+j*68
                    for a,alg in enumerate(ALGS):
                        r=data.get((n,alg))
                        if r:
                            h=109*r[field]/mx
                            parts.append(rect(xx+2+a*19,y+189-h,16,h,COLORS[a]))
                    nm=data.get((n,'BFS'),{}).get('maps',0)
                    parts.append(label(xx+28,y+211,f'{n} ({nm})',12,'middle'))
        parts.append(label(30,619,'Horizontal labels: grid side length (number of maps). Exact values: summary.csv.',14))
        save(out/(field+'.svg'),1010,640,parts)

def example(out,rows):
    parts=[label(25,36,'Detour map: three searches on the same grid',24),
           label(25,61,'Dark = wall    Pale blue = processed    Teal = shortest path    Orange = start / goal',15)]
    for i,r in enumerate(rows):
        x=25+345*i
        lines=(out/('demo-'+r['algorithm']+'.txt')).read_text().splitlines()
        parts.append(label(x,100,'A*' if i==2 else r['algorithm'],21))
        parts.append(rect(x,115,300,300,'#f1f4f6'))
        colors={'#':'#324456','+':'#accce1','*':'#087765','S':'#e38525','G':'#e38525'}
        for y,line in enumerate(lines):
            for j,ch in enumerate(line):
                if ch in colors:parts.append(rect(x+j*6,115+y*6,6,6,colors[ch]))
        parts.append(label(x,447,f"Length {r['length']}   |   Processed {r['expanded']}"))
    save(out/'paths.svg',1050,475,parts)

def dashboard(out):
    # Embed the SVGs so the downloaded HTML is standalone, including PNG export.
    slides=[]
    for name in ['paths','time_ms','expanded']:
        slides.append(f'<section><button onclick="png(this)">PNG 저장</button>'+ (out/(name+'.svg')).read_text(encoding='utf8')+f'<span hidden>{name}</span></section>')
    (out/'report.html').write_text('''<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><title>격자 지도 실험 결과</title>
<style>body{font:16px sans-serif;background:#e9eef1;margin:2em auto;max-width:1100px}section{padding:1em;margin:1em;background:white}svg{display:block;width:100%;height:auto}button{float:right;padding:.6em;cursor:pointer}</style><h1>격자 지도 실험 결과</h1>'''+''.join(slides)+'''
<script>function png(b){const svg=b.parentNode.querySelector('svg'), im=new Image(), url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)],{type:'image/svg+xml;charset=utf-8'}));
im.onload=()=>{const c=document.createElement('canvas');c.width=svg.viewBox.baseVal.width*2;c.height=svg.viewBox.baseVal.height*2;c.getContext('2d').drawImage(im,0,0,c.width,c.height);const a=document.createElement('a');a.download=b.parentNode.querySelector('span').textContent+'.png';a.href=c.toDataURL('image/png');a.click();URL.revokeObjectURL(url)};im.src=url}</script></html>''',encoding='utf8')
