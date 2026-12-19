import {createRemoteJWKSet, jwtVerify} from 'jose';
import pages from './pages.json';

const denied=()=>new Response('Access denied',{status:403,headers:{'Cache-Control':'no-store'}});
let lastIssuer,keys;
async function authorized(req,env){
  const token=req.headers.get('Cf-Access-Jwt-Assertion');
  if(!token||!env.ACCESS_AUD||!env.OWNER_EMAIL||
     !/^https:\/\/[a-z0-9-]+\.cloudflareaccess\.com$/.test(env.ACCESS_ISSUER)) return false;
  if(lastIssuer!==env.ACCESS_ISSUER){
    keys=createRemoteJWKSet(new URL('/cdn-cgi/access/certs',env.ACCESS_ISSUER));
    lastIssuer=env.ACCESS_ISSUER;
  }
  const {payload}=await jwtVerify(token,keys,{issuer:env.ACCESS_ISSUER,
    audience:env.ACCESS_AUD,algorithms:['RS256'],requiredClaims:['exp','email','sub']});
  return payload.type==='app'&&typeof payload.email==='string'&&
    payload.email.toLowerCase()===env.OWNER_EMAIL.trim().toLowerCase();
}

export async function serve(req,env){
  const url=new URL(req.url);
  const name=url.pathname==='/'?'index.html':url.pathname.slice(1);
  if(!Object.hasOwn(pages,name))return new Response('Not found',{status:404});
  // Only internal asset requests use part URLs. Never serve parts to the client.
  const parts=pages[name];
  let i=0;
  const headers={'Content-Type':'text/html; charset=utf-8','Cache-Control':'private, no-store',
    'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
    'X-Frame-Options':'DENY','X-Robots-Tag':'noindex, noarchive',
    'Permissions-Policy':'microphone=(), camera=(), geolocation=()'};
  const body=new ReadableStream({
    async pull(controller){
      if(i===parts.length){controller.close();return}
      const part=await env.ASSETS.fetch(new URL('/'+parts[i++],url));
      if(!part.ok)throw new Error('Missing part');
      controller.enqueue(new Uint8Array(await part.arrayBuffer()));
    }
  });
  return new Response(body,{headers});
}
export default {
  async fetch(req,env){
    if(req.method!=='GET')return denied();
    try{
      if(!(await authorized(req,env)))return denied();
    }catch{return denied()}
    return serve(req,env);
  }
};
