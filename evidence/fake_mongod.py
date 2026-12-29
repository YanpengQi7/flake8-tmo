# fake mongod: answers hello, stays silent on everything else
import socketserver,struct,bson
class H(socketserver.BaseRequestHandler):
    def rd(s,n):
        b=b''
        while len(b)<n:
            c=s.request.recv(n-len(b))
            if not c: raise EOFError
            b+=c
        return b
    def handle(s):
        try:
            while True:
                l,rid,_,op=struct.unpack('<iiii',s.rd(16)); body=s.rd(l-16)
                if op==2004:
                    i=body.index(b'\0',4)+1+8; q=bson.decode(body[i:])
                else: q=bson.decode(body[5:5+struct.unpack('<i',body[5:9])[0]])
                k=next(iter(q)).lower()
                if k not in('hello','ismaster'): continue
                if 'topologyVersion' in q: continue
                d=bson.encode({'ismaster':True,'helloOk':True,'isWritablePrimary':True,'maxBsonObjectSize':16777216,'maxMessageSizeBytes':48000000,'maxWriteBatchSize':100000,'minWireVersion':0,'maxWireVersion':25,'ok':1.0})
                p=struct.pack('<iqii',8,0,0,1)+d if op==2004 else struct.pack('<iB',0,0)+d
                s.request.sendall(struct.pack('<iiii',16+len(p),1,rid,1 if op==2004 else 2013)+p)
        except Exception: pass
class S(socketserver.ThreadingTCPServer): allow_reuse_address=True; daemon_threads=True
S(('127.0.0.1',7017),H).serve_forever()
