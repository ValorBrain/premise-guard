# Fake Messages API. Parent requests (first user text lacks TASKMARK) play SEQ in order;
# subagent requests (their task message carries TASKMARK) get a short text answer. Every request is logged in full.
import http.server, json, sys, os
PORT=int(sys.argv[1]); OUT=sys.argv[2]; SEQ=json.loads(os.environ.get('SEQ','[]')); K=[0]
def texts(c):
    if isinstance(c,str): return [c]
    out=[]
    for b in c or []:
        if not isinstance(b,dict): continue
        if b.get('type')=='text': out.append(b.get('text',''))
        if b.get('type')=='tool_result':
            cc=b.get('content'); out.append('[tool_result%s] '%(' ERR' if b.get('is_error') else '')+(cc if isinstance(cc,str) else ' '.join(i.get('text','') for i in cc or [] if isinstance(i,dict))))
    return out
def sse(w, evs):
    for e,d in evs: w.write(f"event: {e}\ndata: {json.dumps(d)}\n\n".encode())
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        self.send_response(200); self.send_header('content-type','application/json'); self.end_headers(); self.wfile.write(b'{}')
    def do_POST(self):
        n=int(self.headers.get('content-length',0)); raw=self.rfile.read(n)
        try: req=json.loads(raw)
        except Exception: req={}
        if 'count_tokens' in self.path:
            b=b'{"input_tokens":100}'; self.send_response(200); self.send_header('content-type','application/json'); self.send_header('content-length',str(len(b))); self.end_headers(); self.wfile.write(b); return
        msgs=req.get('messages',[]); tools=[t.get('name') for t in req.get('tools',[]) if isinstance(t,dict)]
        alltext=' '.join(t for m in msgs for t in texts(m.get('content')))
        sysl=req.get('system'); systext=sysl if isinstance(sysl,str) else ' '.join(b.get('text','') for b in sysl or [] if isinstance(b,dict))
        first_user=' '.join(texts(msgs[0].get('content'))) if msgs else ''
        kind='side'
        if tools: kind='sub' if 'TASKMARK' in first_user else 'parent'
        step={"text":"ok"}
        if kind=='parent':
            step=SEQ[K[0]] if K[0]<len(SEQ) else {"text":"done"}; K[0]+=1
        elif kind=='sub': step={"text":"Subagent summary: checked nothing."}
        with open(OUT,'a') as f: f.write(json.dumps({"kind":kind,"model":req.get('model'),"tools":tools,"step":step,"system":systext,"msgs":[(m.get('role'),texts(m.get('content'))) for m in msgs]})+'\n')
        if 'tool' in step:
            blocks=[("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":f"toolu_lab{K[0]}","name":step['tool'],"input":{}}}),
                    ("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":json.dumps(step['input'])}}),
                    ("content_block_stop",{"type":"content_block_stop","index":0})]; stop="tool_use"
        else:
            blocks=[("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}),
                    ("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":step['text']}}),
                    ("content_block_stop",{"type":"content_block_stop","index":0})]; stop="end_turn"
        self.send_response(200); self.send_header('content-type','text/event-stream'); self.end_headers()
        sse(self.wfile,[("message_start",{"type":"message_start","message":{"id":"msg_x","type":"message","role":"assistant","model":req.get('model','m'),"content":[],"stop_reason":None,"usage":{"input_tokens":1,"output_tokens":1}}})]+blocks+
            [("message_delta",{"type":"message_delta","delta":{"stop_reason":stop},"usage":{"output_tokens":1}}),("message_stop",{"type":"message_stop"})])
http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
