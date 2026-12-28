import sys
r=open(sys.argv[1],'rb').read()
R=['b','c','d','e','h','l','(hl)','a']; rp=['bc','de','hl','sp']; rp2=['bc','de','hl','af']; cond=['nz','z','nc','c']; alu=['add a','adc a','sub','sbc a','and','xor','or','cp'];
def dis(p):
 o=r[p]; x=o>>6;y=(o>>3)&7;z=o&7;q=y&1;P=y>>1;n=r[p+1]; nn=n|r[p+2]<<8;rel=(p+2+(n if n<128 else n-256))&65535; l=1
 if x==0:
  if z==0:
   if y==0:s='nop'
   elif y==1:s=f'ld ({nn:04x}),sp';l=3
   elif y==2:s='stop';l=2
   elif y==3:s=f'jr {rel:04x}';l=2
   else:s=f'jr {cond[y-4]},{rel:04x}';l=2
  elif z==1:
   if not q:s=f'ld {rp[P]},{nn:04x}';l=3
   else:s=f'add hl,{rp[P]}'
  elif z==2:
   a=['(bc)','(de)','(hl+)','(hl-)'][P];s=f'ld {a},a' if not q else f'ld a,{a}'
  elif z==3:s=('dec ' if q else 'inc ')+rp[P]
  elif z==4:s='inc '+R[y]
  elif z==5:s='dec '+R[y]
  elif z==6:s=f'ld {R[y]},{n:02x}';l=2
  else:s=['rlca','rrca','rla','rra','daa','cpl','scf','ccf'][y]
 elif x==1:s='halt' if y==z==6 else f'ld {R[y]},{R[z]}'
 elif x==2:s=f'{alu[y]},{R[z]}'
 else:
  if z==0:
   if y<4:s='ret '+cond[y]
   else:s=[f'ldh ({n:02x}),a',f'add sp,{n:02x}',f'ldh a,({n:02x})',f'ld hl,sp+{n:02x}'][y-4];l=2
  elif z==1:s='pop '+rp2[P] if not q else ['ret','reti','jp hl','ld sp,hl'][P]
  elif z==2:
   if y<4:s=f'jp {cond[y]},{nn:04x}';l=3
   elif y in (4,6):s='ldh (c),a' if y==4 else 'ldh a,(c)'
   else:s=f'ld ({nn:04x}),a' if y==5 else f'ld a,({nn:04x})';l=3
  elif z==3:
   if y==0:s=f'jp {nn:04x}';l=3
   elif y==1:s=f'cb {n:02x}';l=2
   else:s={6:'di',7:'ei'}.get(y,'invalid')
  elif z==4:s=f'call {cond[y]},{nn:04x}' if y<4 else 'invalid';l=3 if y<4 else 1
  elif z==5:
   if not q:s='push '+rp2[P]
   elif P==0:s=f'call {nn:04x}';l=3
   else:s='invalid'
  elif z==6:s=f'{alu[y]},{n:02x}';l=2
  else:s=f'rst {y*8:02x}'
 return l,s
if __name__=='__main__':
 p=int(sys.argv[1],16);end=int(sys.argv[2],16)
 while p<end:
  l,s=dis(p);print(f'{p:04x} {r[p:p+l].hex():6s} {s}');p+=l
