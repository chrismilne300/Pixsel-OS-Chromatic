from html.parser import HTMLParser
import re
class Parser(HTMLParser):
 def __init__(self): super().__init__(convert_charrefs=True); self.tables=[]; self.table=None; self.row=None; self.cell=None; self.heading=None; self.last_heading=''
 def handle_starttag(self,tag,attrs):
  if tag in ('h1','h2','h3','h4'): self.heading=[]
  if tag=='table':
   self.table=[]; self.tables.append((self.last_heading,self.table))
  if tag=='tr' and self.table is not None: self.row=[]
  if tag in ('td','th') and self.row is not None:self.cell=[]
 def handle_data(self,data):
  if self.heading is not None:self.heading.append(data)
  if self.cell is not None:self.cell.append(data)
 def handle_endtag(self,tag):
  if tag in ('h1','h2','h3','h4') and self.heading is not None:
   self.last_heading=' '.join(''.join(self.heading).split());self.heading=None
  if tag in ('td','th') and self.cell is not None:
   self.row.append(' '.join(''.join(self.cell).split()));self.cell=None
  if tag=='tr' and self.row is not None:
   self.table.append(self.row);self.row=None
  if tag=='table':self.table=None
def parse(path):
 p=Parser();p.feed(open(path,encoding='utf-8',errors='replace').read());return p.tables
if __name__=='__main__':
 import sys
 for i,(h,t) in enumerate(parse(sys.argv[1])):
  if i>=35:break
  print(i,h,len(t))
  for r in t[:min(4,len(t))]: print(' ',r)
