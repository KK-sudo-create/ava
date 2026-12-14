from decimal import Decimal, ROUND_HALF_UP
import os,json,uuid,base64,urllib.request,urllib.error,getpass
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
SERVICES=[('Google & Meta Ads',35000),('SEO – catalogue package',50000),('Social Media Marketing',50000),('Full Stack Marketing',100000),('Startup Package',49999),('E commerce website',79999),('Inventory web Application',300000),('Google Ads',75000),('Meta Ads',500000),('Corporate Website',79999),('CPA Web Application',500000),('Envelope Cover',2000),('Business Card',4000),('Letter Head',2000),('Search Engine optimization',120000),('Local SEO (GMB)',90000),('Landing Page',15000)]
RATE=Decimal("92.26125947419650971292550271")
def cents(n): return int((Decimal(n)*500/RATE).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
class Handler(BaseHTTPRequestHandler):
 def send(self,status,data,kind='application/json'):
  self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data if isinstance(data,bytes) else json.dumps(data).encode())
 def do_GET(self):
  if self.path=='/services': self.send(200,[(name,cents(price)) for name,price in SERVICES])
  elif self.path=='/': self.send(200,Path(__file__).with_name('index.html').read_bytes(),'text/html; charset=utf-8')
  else:self.send(404,{'error':'Not found'})
 def do_POST(self):
  if self.path!='/pay':return self.send(404,{'error':'Not found'})
  try:
   n=int(self.headers.get('Content-Length',0)); assert 0<n<8192
   d=json.loads(self.rfile.read(n)); ids=d['services']; assert isinstance(ids,list) and ids and len(ids)==len(set(ids)) and all(type(i)==int and 0<=i<len(SERVICES) for i in ids)
   amount=sum(cents(SERVICES[i][1]) for i in ids)
  except Exception:return self.send(400,{'error':'Select valid services.'})
  if not 3500<=amount<=1000000:return self.send(400,{'error':'Card subtotal must be between $35 and $10,000.'})
  ref='AVAVA-'+uuid.uuid4().hex
  payload=dict(amount=f'{Decimal(amount)/100:.2f}',currency='USD',country_code='US',payment_method='CARD',merchant_reference=ref)
  req=urllib.request.Request('https://useprimepay.com/api/v1/merchants/payments/payin/',data=json.dumps(payload).encode(),headers={'Authorization':'Basic '+AUTH,'Content-Type':'application/json','Idempotency-Key':ref})
  try:
   with urllib.request.urlopen(req,timeout=40) as r: result=json.load(r)
   data=result['data']; url=data['payment_url']; assert url.startswith('https://') and data.get('transaction_environment')=='sandbox'
   self.send(200,{'url':url,'reference':ref})
  except urllib.error.HTTPError as e:
   self.send(502,{'error':'PrimePay rejected the request (HTTP %s). Check dashboard.' % e.code})
  except Exception:self.send(502,{'error':'Could not verify sandbox checkout. Check dashboard before retrying.'})
if __name__=='__main__':
 client=os.getenv('PRIMEPAY_CLIENT_ID') or input('Sandbox client ID: ').strip()
 if not client.startswith('pp_sandbox_'):raise SystemExit('Sandbox credentials only')
 secret=os.getenv('PRIMEPAY_SECRET') or getpass.getpass('Client secret: ')
 AUTH=base64.b64encode((client+':'+secret).encode()).decode()
 print('Open http://127.0.0.1:8000');HTTPServer(('127.0.0.1',8000),Handler).serve_forever()
