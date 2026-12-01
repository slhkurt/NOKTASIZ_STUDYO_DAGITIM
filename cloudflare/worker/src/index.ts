interface Env {
  DB: D1Database;
  APP_ORIGIN: string;
  SINGLE_USER_EMAIL: string;
  JWT_SECRET: string;
  RESEND_API_KEY: string;
  FROM_EMAIL: string;
  TOKEN_ISSUER?: string;
  ACCESS_TOKEN_MINUTES?: string;
  REFRESH_TOKEN_DAYS?: string;
}
const encoder = new TextEncoder();
const json = (data: unknown, status = 200, headers: HeadersInit = {}) =>
  new Response(JSON.stringify(data), { status, headers: { "content-type": "application/json; charset=utf-8", ...headers } });
const nowIso = () => new Date().toISOString();
const b64url = (bytes: Uint8Array) => btoa(String.fromCharCode(...bytes)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const fromB64url = (s: string) => Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")), c=>c.charCodeAt(0));
const randomToken = (n=32) => { const b=new Uint8Array(n); crypto.getRandomValues(b); return b64url(b); };
async function digest(value:string){return b64url(new Uint8Array(await crypto.subtle.digest("SHA-256",encoder.encode(value))));}
async function passwordHash(password:string){
  const salt=crypto.getRandomValues(new Uint8Array(16));
  const key=await crypto.subtle.importKey("raw",encoder.encode(password),"PBKDF2",false,["deriveBits"]);
  const bits=await crypto.subtle.deriveBits({name:"PBKDF2",salt,iterations:310000,hash:"SHA-256"},key,256);
  return `pbkdf2_sha256$310000$${b64url(salt)}$${b64url(new Uint8Array(bits))}`;
}
async function verifyPassword(password:string,stored:string){
  const [scheme,iterations,salt,expected]=stored.split("$");
  if(scheme!=="pbkdf2_sha256") return false;
  const key=await crypto.subtle.importKey("raw",encoder.encode(password),"PBKDF2",false,["deriveBits"]);
  const bits=new Uint8Array(await crypto.subtle.deriveBits({name:"PBKDF2",salt:fromB64url(salt),iterations:Number(iterations),hash:"SHA-256"},key,256));
  const a=b64url(bits), b=expected;
  return a.length===b.length && [...a].reduce((n,c,i)=>n+(c===b[i]?0:1),0)===0;
}
async function signJwt(userId:number,env:Env){
  const now=Math.floor(Date.now()/1000), exp=now+Number(env.ACCESS_TOKEN_MINUTES||20)*60;
  const header=b64url(encoder.encode(JSON.stringify({alg:"HS256",typ:"JWT"})));
  const payload=b64url(encoder.encode(JSON.stringify({sub:String(userId),type:"access",iss:env.TOKEN_ISSUER||"noktasiz-studyo",iat:now,exp})));
  const data=`${header}.${payload}`;
  const key=await crypto.subtle.importKey("raw",encoder.encode(env.JWT_SECRET),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
  const sig=new Uint8Array(await crypto.subtle.sign("HMAC",key,encoder.encode(data)));
  return `${data}.${b64url(sig)}`;
}
async function authUser(request:Request,env:Env){
  const token=(request.headers.get("authorization")||"").replace(/^Bearer\s+/i,"");
  const [h,p,s]=token.split(".");
  if(!h||!p||!s) return null;
  try{
    const key=await crypto.subtle.importKey("raw",encoder.encode(env.JWT_SECRET),{name:"HMAC",hash:"SHA-256"},false,["verify"]);
    if(!await crypto.subtle.verify("HMAC",key,fromB64url(s),encoder.encode(`${h}.${p}`))) return null;
    const payload=JSON.parse(new TextDecoder().decode(fromB64url(p)));
    if(payload.type!=="access"||payload.exp<=Date.now()/1000||payload.iss!==(env.TOKEN_ISSUER||"noktasiz-studyo")) return null;
    return await env.DB.prepare("SELECT id,email,role,is_active,is_verified,created_at FROM users WHERE id=? AND is_active=1").bind(Number(payload.sub)).first<any>();
  }catch{return null;}
}
async function sendVerification(email:string,token:string,env:Env){
  const url=`${env.APP_ORIGIN}/account/verify-email?token=${encodeURIComponent(token)}`;
  const response=await fetch("https://api.resend.com/emails",{method:"POST",headers:{"Authorization":`Bearer ${env.RESEND_API_KEY}`,"Content-Type":"application/json"},body:JSON.stringify({from:env.FROM_EMAIL,to:[email],subject:"NOKTASIZ STÜDYO e-posta doğrulama",text:`Hesabını doğrulamak için bağlantıyı aç: ${url}\nBağlantı 24 saat geçerlidir.`})});
  if(!response.ok) throw new Error("E-posta gönderimi başarısız.");
}
function userDto(u:any){return {id:u.id,email:u.email,role:u.role,is_active:Boolean(u.is_active),is_verified:Boolean(u.is_verified),created_at:u.created_at};}
async function handle(request:Request,env:Env){
  const url=new URL(request.url), path=url.pathname.replace(/^\/api\/v1/,"");
  if(request.method==="OPTIONS") return new Response(null,{status:204});
  if(path==="/health"&&request.method==="GET") return json({status:"ok",service:"NOKTASIZ STÜDYO API"});
  if(path==="/system/status"&&request.method==="GET"){
    const row=await env.DB.prepare("SELECT COUNT(*) AS count FROM users").first<any>();
    return json({status:"operational",environment:"production",single_user_mode:true,registration_enabled:Number(row?.count||0)===0});
  }
  if(path==="/system/version"&&request.method==="GET") return json({name:"NOKTASIZ STÜDYO / DAĞITIM",version:"cloudflare-auth-0.1"});
  if(path==="/auth/register"&&request.method==="POST"){
    const body=await request.json<any>(), email=String(body.email||"").trim().toLowerCase(), password=String(body.password||"");
    if(!email.includes("@")||password.length<12||password.length>128) return json({detail:"Geçerli e-posta ve en az 12 karakterli şifre gir."},422);
    if(!env.SINGLE_USER_EMAIL||email!==env.SINGLE_USER_EMAIL.trim().toLowerCase()) return json({detail:"Bu özel stüdyoya yalnızca izin verilen e-posta adresi kaydolabilir."},403);
    const count=await env.DB.prepare("SELECT COUNT(*) AS count FROM users").first<any>();
    if(Number(count?.count||0)>0) return json({detail:"Özel stüdyo hesabı zaten oluşturulmuş. Yeni kayıt kapalıdır."},403);
    const exists=await env.DB.prepare("SELECT id FROM users WHERE email=?").bind(email).first();
    if(exists) return json({detail:"Bu e-posta adresi zaten kayıtlı."},409);
    if(!env.RESEND_API_KEY||!env.FROM_EMAIL) return json({detail:"E-posta doğrulama servisi henüz yapılandırılmadı. Yönetici ayarları tamamlamalı."},503);
    const hash=await passwordHash(password);
    const result=await env.DB.prepare("INSERT INTO users(email,password_hash,role,is_active,is_verified) VALUES(?,?,'artist',1,0)").bind(email,hash).run();
    const id=Number(result.meta.last_row_id), raw=randomToken();
    await env.DB.prepare("INSERT INTO email_action_tokens(user_id,purpose,token_hash,expires_at) VALUES(?,'verify_email',?,?)").bind(id,await digest(raw),new Date(Date.now()+86400000).toISOString()).run();
    try{await sendVerification(email,raw,env);}catch(e){await env.DB.prepare("DELETE FROM users WHERE id=?").bind(id).run();return json({detail:"Doğrulama e-postası gönderilemedi. E-posta ayarlarını kontrol et."},503);}
    const user=await env.DB.prepare("SELECT id,email,role,is_active,is_verified,created_at FROM users WHERE id=?").bind(id).first<any>();
    return json(userDto(user),201);
  }
  if(path==="/auth/verify-email"&&request.method==="POST"){
    const body=await request.json<any>(), token=String(body.token||"");
    const row=await env.DB.prepare("SELECT id,user_id FROM email_action_tokens WHERE token_hash=? AND purpose='verify_email' AND used_at IS NULL AND expires_at>?").bind(await digest(token),nowIso()).first<any>();
    if(!row) return json({detail:"Bağlantı geçersiz veya süresi dolmuş."},400);
    await env.DB.batch([env.DB.prepare("UPDATE users SET is_verified=1,updated_at=? WHERE id=?").bind(nowIso(),row.user_id),env.DB.prepare("UPDATE email_action_tokens SET used_at=? WHERE id=?").bind(nowIso(),row.id)]);
    return json({message:"E-posta adresin doğrulandı. Artık giriş yapabilirsin.",is_verified:true});
  }
  if(path==="/auth/resend-verification"&&request.method==="POST"){
    const body=await request.json<any>(),email=String(body.email||"").trim().toLowerCase();
    const user=await env.DB.prepare("SELECT id,email,is_verified FROM users WHERE email=? AND is_active=1").bind(email).first<any>();
    if(user&&!user.is_verified){
      const recent=await env.DB.prepare("SELECT id FROM email_action_tokens WHERE user_id=? AND purpose='verify_email' AND created_at>?").bind(user.id,new Date(Date.now()-60000).toISOString()).first();
      if(!recent){const raw=randomToken();await env.DB.prepare("INSERT INTO email_action_tokens(user_id,purpose,token_hash,expires_at) VALUES(?,'verify_email',?,?)").bind(user.id,await digest(raw),new Date(Date.now()+86400000).toISOString()).run();await sendVerification(email,raw,env);}
    }
    return json({message:"Adres kayıtlı ve doğrulama gerekiyorsa yeni bir bağlantı gönderilecektir."});
  }
  if(path==="/auth/login"&&request.method==="POST"){
    const body=await request.json<any>(),email=String(body.email||"").trim().toLowerCase(),password=String(body.password||"");
    const user=await env.DB.prepare("SELECT * FROM users WHERE email=? AND is_active=1").bind(email).first<any>();
    if(!user||!await verifyPassword(password,user.password_hash)) return json({detail:"E-posta veya şifre hatalı."},401);
    if(!user.is_verified) return json({detail:"Giriş yapmadan önce e-posta adresini doğrulamalısın."},403);
    const refresh=randomToken(48), days=Number(env.REFRESH_TOKEN_DAYS||14);
    await env.DB.prepare("INSERT INTO user_sessions(user_id,refresh_token_hash,expires_at) VALUES(?,?,?)").bind(user.id,await digest(refresh),new Date(Date.now()+days*86400000).toISOString()).run();
    const cookie=`noktasiz_refresh=${refresh}; HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth; Max-Age=${days*86400}`;
    return json({access_token:await signJwt(user.id,env),token_type:"bearer",user:userDto(user)},200,{"set-cookie":cookie});
  }
  if(path==="/auth/refresh"&&request.method==="POST"){
    const cookie=request.headers.get("cookie")||"",refresh=cookie.match(/(?:^|;\\s*)noktasiz_refresh=([^;]+)/)?.[1];
    if(!refresh) return json({detail:"Oturum bulunamadı."},401);
    const session=await env.DB.prepare("SELECT user_id FROM user_sessions WHERE refresh_token_hash=? AND revoked_at IS NULL AND expires_at>?").bind(await digest(decodeURIComponent(refresh)),nowIso()).first<any>();
    if(!session) return json({detail:"Oturum süresi dolmuş."},401);
    const user=await env.DB.prepare("SELECT id,email,role,is_active,is_verified,created_at FROM users WHERE id=? AND is_active=1").bind(session.user_id).first<any>();
    if(!user) return json({detail:"Hesap bulunamadı."},401);
    return json({access_token:await signJwt(user.id,env),user:userDto(user)});
  }
  if(path==="/auth/logout"&&request.method==="POST"){
    const cookie=request.headers.get("cookie")||"",refresh=cookie.match(/(?:^|;\\s*)noktasiz_refresh=([^;]+)/)?.[1];
    if(refresh) await env.DB.prepare("UPDATE user_sessions SET revoked_at=? WHERE refresh_token_hash=?").bind(nowIso(),await digest(decodeURIComponent(refresh))).run();
    return json({message:"Oturum kapatıldı."},200,{"set-cookie":"noktasiz_refresh=; HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth; Max-Age=0"});
  }
  if(path==="/auth/me"&&request.method==="GET"){
    const user=await authUser(request,env);return user?json(userDto(user)):json({detail:"Yetkisiz."},401);
  }
  return json({detail:"API endpoint henüz Cloudflare sürümüne taşınmadı."},404);
}
export default {
 async fetch(request:Request,env:Env):Promise<Response>{
  const origin=request.headers.get("origin");
  const allowed=origin===env.APP_ORIGIN;
  try{
    const response=await handle(request,env);
    const headers=new Headers(response.headers);
    if(allowed){headers.set("Access-Control-Allow-Origin",origin!);headers.set("Access-Control-Allow-Credentials","true");headers.set("Access-Control-Allow-Methods","GET,POST,OPTIONS");headers.set("Access-Control-Allow-Headers","Authorization,Content-Type");headers.set("Vary","Origin");}
    return new Response(response.body,{status:response.status,statusText:response.statusText,headers});
  }catch(error){console.error("NOKTASIZ API error",error);return json({detail:"Sunucu hatası oluştu."},500);}
 }
};
