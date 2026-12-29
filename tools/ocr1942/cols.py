"""Column splitting for the 1942 scans, from the word boxes in the PDFs' Acrobat text layer (run where pdftotext is installed)."""
import re, html, sys, subprocess
def words_of(pdf, page):
    s = subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-bbox-layout',pdf,'-'],capture_output=True,text=True).stdout
    return [(float(a),float(b),float(c),float(d),html.unescape(w)) for a,b,c,d,w in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>',s)]
def gutter(ws):
    """The column gutter: the x in the middle of the printed area that the fewest words cross.
    Columns divided by a printed rule leave almost no white space, so a near-empty band is enough."""
    x0=min(w[0] for w in ws); x1=max(w[2] for w in ws); W=x1-x0; n=600
    cov=[0]*n
    for a,b,c,d,_ in ws:
        for i in range(max(0,int((a-x0)/W*(n-1))), min(n-1,int((c-x0)/W*(n-1)))+1): cov[i]+=1
    lo,hi=int(n*0.35),int(n*0.65)
    m=min(cov[lo:hi]); best=(0,None); run=0
    for i in range(lo,hi):
        if cov[i]==m: run+=1
        else:
            if run>best[0]: best=(run,i-run//2)
            run=0
    if run>best[0]: best=(run,hi-run//2)
    lines_n=max(1,len({round((w[1]+w[3])/2/3) for w in ws}))
    if best[1] is None or m > max(2, 0.06*lines_n): return None, x0, x1, 0
    return x0 + best[1]/(n-1)*W, x0, x1, best[0]/n*W
def lines(ws, tol=2.5):
    ws=sorted(ws,key=lambda w:((w[1]+w[3])/2,w[0])); out=[]
    for w in ws:
        yc=(w[1]+w[3])/2
        if out and abs(yc-out[-1][0])<tol: out[-1][1].append(w)
        else: out.append([yc,[w]])
    return [(round(y,1),' '.join(x[4] for x in sorted(l,key=lambda w:w[0]))) for y,l in out]
if __name__=='__main__':
    pdf, page = sys.argv[1], int(sys.argv[2])
    ws=words_of(pdf,page); g,x0,x1,gw=gutter(ws)
    print(f'page {page}: {len(ws)} words, print area x {x0:.0f}-{x1:.0f}, gutter at {g} (gap {gw:.1f} pt)')
