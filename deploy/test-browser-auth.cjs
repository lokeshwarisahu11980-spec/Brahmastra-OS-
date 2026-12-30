// Exercise native form submissions with a throwaway origin and password.
const {chromium}=require('playwright');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');
const http=require('node:http');
const source=readFileSync('live/identity.py','utf8');
const policy=source.match(/"Referrer-Policy": "([^"]+)"/)[1];
const origins=[];
const server=http.createServer((req,res)=>{
 res.setHeader('Referrer-Policy',policy);
 res.setHeader('Content-Type','text/html');
 if(req.method==='POST')origins.push(req.headers.origin);
 res.end(req.url==='/login'?'<form action="/logout" method="post"><button>Sign out</button></form>':readFileSync('live/signin.html'));
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const base='http://127.0.0.1:'+server.address().port;
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/chromium'});
 try {
  const page=await browser.newPage({viewport:{width:390,height:844}});
  await page.goto(base);
  await page.fill('input[name=password]','local-test-only');
  await page.click('form[action="/login"] button');
  await page.click('form[action="/logout"] button');
  await page.waitForSelector('form[action="/login"]');
  assert.deepEqual(origins,[base,base]);
  console.log('PASS browser origin on sign-in and sign-out');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close());
