"""Lightweight reader for local GZip schematics and writer for vanilla builds."""
from pathlib import Path
import struct,gzip,math,collections
C=collections.Counter

def decode(p,full=False,*,raw_longs=False):
 with gzip.open(p,'rb') as f:
  def num(fmt):return struct.unpack('>'+fmt,f.read(struct.calcsize('>'+fmt)))[0]
  def st():return f.read(num('H')).decode('utf-8','replace')
  def read(t):
   if 1<=t<=6:return num(' bhiqfd'[t])
   if t==8:return st()
   if t in (7,11,12):
    n=num('i')
    if raw_longs and t==12:
     if n<0:raise ValueError('Negative long array length')
     buf=f.read(n*8)
     if len(buf)!=n*8:raise EOFError('Truncated long array')
     return buf
    if full and t==12:return struct.unpack('>'+str(n)+'Q',f.read(n*8))
    f.seek(n*{7:1,11:4,12:8}[t],1)
    return n
   if t==9:
    a=num('B');n=num('i')
    return [read(a) for i in range(n)]
   if t==10:
    data={}
    while (a:=num('B')):
     k=st(); data[k]=read(a)
    return data
   raise ValueError(t)
  if num('B')!=10: raise ValueError('Not a compound')
  st();return read(10)
def xyz(d):return tuple(d[k] for k in 'xyz')
def unpack(r):
 w,h,d=map(abs,xyz(r['Size'])); pal=r['BlockStatePalette'];arr=r['BlockStates'];bits=max(2,(len(pal)-1).bit_length());mask=(1<<bits)-1
 for i in range(w*h*d):
  j,off=divmod(i*bits,64);v=arr[j]>>off
  if off+bits>64:v|=arr[j+1]<<(64-off)
  yield (i%w,i//(w*d),i//w%d),pal[v&mask]

class Long(int): pass
class Indices(tuple): pass

def string(s):
 # Java modified UTF-8. Names and descriptions in the BMP are sufficient here.
 b=s.encode('utf8')
 if '\0' in s or any(ord(c)>65535 for c in s): raise ValueError('Use BMP text')
 return struct.pack('>H',len(b))+b

def encode(v):
 if isinstance(v,Indices):
  return 12,struct.pack('>i'+str(len(v))+'Q',len(v),*v)
 if isinstance(v,Long): return 4,struct.pack('>q',v)
 if isinstance(v,int): return 3,struct.pack('>i',v)
 if isinstance(v,str): return 8,string(v)
 if isinstance(v,list):
  return 9,struct.pack('>Bi',10,len(v))+b''.join(encode(c)[1] for c in v)
 if isinstance(v,dict):
  parts=[]
  for k,x in v.items():
   t,p=encode(x);parts.append(bytes([t])+string(k)+p)
  return 10,b''.join(parts)+b'\0'
 raise TypeError(v)

def packed(values,n):
 bits=max(2,(n-1).bit_length())
 data=[0]*((len(values)*bits+63)//64)
 for i,v in enumerate(values):
  j,k=divmod(i*bits,64)
  data[j]|=(v<<k)&((1<<64)-1)
  if k+bits>64:data[j+1]|=v>>(64-k)
 return Indices(data)

def write(path,root):
 path.write_bytes(gzip.compress(b'\x0a\0\0'+encode(root)[1],mtime=0))
