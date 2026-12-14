from decimal import Decimal, ROUND_HALF_UP
import os,json,uuid,base64,urllib.request,urllib.error
from http.server import BaseHTTPRequestHandler
SERVICES=[('Google & Meta Ads',35000),('SEO – catalogue package',50000),('Social Media Marketing',50000),('Full Stack Marketing',100000),('Startup Package',49999),('E commerce website',79999),('Inventory web Application',300000),('Google Ads',75000),('Meta Ads',500000),('Corporate Website',79999),('CPA Web Application',500000),('Envelope Cover',2000),('Business Card',4000),('Letter Head',2000),('Search Engine optimization',120000),('Local SEO (GMB)',90000),('Landing Page',15000)]
RATE=Decimal("92.26125947419650971292550271")
def cents(n): return int((Decimal(n)*500/RATE).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
class handler(BaseHTTPRequestHandler):
 def send(self,status,data,kind='application/json'):
  self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data if isinstance(data,bytes) else json.dumps(data).encode())
 def do_POST(self):
  client=os.getenv('PRIMEPAY_CLIENT_ID',''); secret=os.getenv('PRIMEPAY_SECRET','')
  if not client.startswith('pp_sandbox_') or not secret:return self.send(503,{'error':'Configure sandbox credentials in Vercel.'})
  AUTH=base64.b64encode((client+':'+secret).encode()).decode()
  try:
   n=int(self.headers.get('Content-Length',0)); assert 0<n<8192
   d=json.loads(self.rfile.read(n)); ids=d['services']; assert isinstance(ids,list) and ids and len(ids)==len(set(ids)) and all(type(i)==int and 0<=i<len(SERVICES) for i in ids)
   amount=sum(cents(SERVICES[i][1]) for i in ids)
  except Exception:return self.send(400,{'error':'Select valid services.'})
  if not 3500<=amount<=1000000:return self.send(400,{'error':'Card subtotal must be between $35 and $10,000.'})
  ref='AVAVA-'+uuid.uuid4().hex
  payload=dict(amount=f'{Decimal(amount)/100:.2f}',currency='USD',country_code='US',payment_method='CARD',merchant_reference=ref)
  req=urllib.request.Request('https://useprimepay.com/api/v1/merchants/payments/payin/',data=json.dumps(payload).encode(),headers={'Authorization':'Basic '+AUTH,'Content-Type':'application/json','Idempotency-Key':ref,'User-Agent':'AvavaVentures-Sandbox/1.0','Accept':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=40) as r: result=json.load(r)
   data=result['data']; url=data['payment_url']; assert url.startswith('https://') and data.get('transaction_environment')=='sandbox'
   self.send(200,{'url':url,'reference':ref})
  except urllib.error.HTTPError as e:
   detail=e.read(2000).decode('utf-8',errors='replace')
   print('PrimePay HTTP status:',e.code)
   print('PrimePay request ID:',e.headers.get('x-request-id'))
   print('Cloudflare Ray:',e.headers.get('cf-ray'))
   print('PrimePay error:', 'Cloudflare error code: 1010' if 'error code: 1010' in detail else 'Upstream rejection; consult provider using request ID.')
   self.send(502,{'error':f'PrimePay rejected the request (HTTP {e.code}). Check runtime logs.'})
  except Exception:self.send(502,{'error':'Could not verify sandbox checkout. Check dashboard before retrying.'})
