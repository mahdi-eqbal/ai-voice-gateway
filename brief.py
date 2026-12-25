"""Offline, aggregate-only sales brief. No API access."""
from pathlib import Path
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from pypdf import PdfReader
from commercial import estimate,scenarios

def read(name):
    return json.loads(Path('evidence',name+'.json').read_text())
a,b,d=map(read,['retell-auto-p02','receipt-batch','desk-handoff'])
assert a['parsed_line']==dict(part='F15',qty=50,unit='each') and a['events']==['intake']
assert a['status']=='hold' and a['replay']=='receipt cached'
assert b['passed'] and b['attempts']==b['verified_hold']==17 and not(b['orders'] or b['outbox'])
assert b['at'].startswith('2026-12-20')
assert [e[1] for e in d['events']]==['draft','ack','edit','cancel'] and not d['p02_attempts_for_ticket']
base=scenarios[1]
assert base==('base',900,3,.75,6,2.5,24,300,.08)
assert estimate(base)['net_gbp']==339 and estimate(base,.5,1)['net_gbp']==-160.5
out=Path('docs/Fenmere-brief.pdf')
w,h=A4
c=Canvas(str(out),pagesize=A4)
c.setTitle('Fenmere | Voice enquiries for HVAC suppliers')
c.setAuthor('Fenmere')
dark='#103D38'
green='#126653'
lime='#CAED91'
grey='#415957'
def rect(x,y,width,height,color):
    c.setFillColor(HexColor(color))
    c.rect(x,h-y-height,width,height,fill=1,stroke=0)
def text(x,y,s,n=11,color=dark,font='Helvetica'):
    assert x+stringWidth(s,font,n)<w-26,s
    c.setFillColor(HexColor(color))
    c.setFont(font,n)
    c.drawString(x,h-y,s)
def label(x,y,s,color=green):
    text(x,y,s,10,color,'Helvetica-Bold')
rect(0,0,w,218,dark)
text(38,40,'FENMERE',16,lime,'Helvetica-Bold')
label(402,39,'HVAC  /  LAB BRIEF',lime)
text(36,100,'From a voice enquiry',38,'#FFFFFF','Times-Roman')
text(36,140,'to a reviewable request',38,'#FFFFFF','Times-Roman')
text(38,182,'Capture the product and quantity. Give the desk a chance to resolve uncertainty.',12,'#E6F4E8')
label(38,250,'01    /    TWO SYNTHETIC REQUESTS')
for x,title,lines in [
(38,'A confirmed line',['The voice assistant captured 50 units of','filter F15. Simulated reviewers checked','the line. The sandbox logged one intake','and held it for review. A repeat request','returned the same receipt.']),
(310,'An uncertain product',['The system sent an unclear product to','the desk. An operator acknowledged it','and corrected the line. The caller then','cancelled. The request stopped before','any downstream submission.'])]:
    text(x,284,title,21,dark,'Times-Roman')
    for i,line in enumerate(lines):text(x,308+16*i,line,11,grey)
rect(38,396,w-76,107,'#EAF3E7')
label(52,417,'02    /    SAVED SANDBOX AUDIT     20 DEC 2026')
for x,v,k in [(52,'17 / 17','receipts matched to holds'),(269,'0','orders created'),(422,'0','outbound items')]:
    text(x,460,v,29,dark,'Helvetica-Bold')
    text(x,483,k,10,grey)
label(38,539,'03    /    ILLUSTRATIVE MONTHLY ECONOMICS')
text(38,567,'What if 900 calls move through the desk?',21,dark,'Times-Roman')
text(38,590,'At £24 per staff hour, reducing average handling from 6 to 3.625 minutes frees £855 of capacity.',10,grey)
text(38,606,'This assumes 75% take 2.5 minutes and the rest take 7. Fixed cost is £300 plus £0.08 per call minute.',10,grey)
for y,value,description in [(645,'+£339','All saved time is usable. Calls average 3 minutes and cost £516 in total.'),(685,'-£160.50','Half the time is usable. Calls average 4 minutes and cost £588 in total.')]:
    text(38,y,value,18,green if y==645 else '#90432B','Helvetica-Bold')
    text(152,y-2,description,10,grey)
rect(38,711,w-76,1,'#BBD1C7')
label(38,738,'PILOT BOUNDARIES')
text(38,759,'These are historical tests and modelled values. Live stock, pricing, telephony and order entry',11,grey)
text(38,775,'remain outside this trial. A staffed pilot would measure accuracy, review time and actual costs.',11,grey)
text(38,812,'FENMERE    /    COMMERCIAL PREVIEW',9,green,'Helvetica-Bold')
c.save()
pdf=PdfReader(out)
assert len(pdf.pages)==1
content=pdf.pages[0].extract_text()
assert all(x in content for x in ['17 / 17','+£339','-£160.50','F15'])
assert all(x not in content for x in [a['ticket'],a['case'],d['ticket']])
print('PASS',out)
