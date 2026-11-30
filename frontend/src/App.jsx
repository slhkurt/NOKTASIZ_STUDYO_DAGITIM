import {useEffect,useState} from "react";
import {Activity,Disc3,Music2,Radio,ShieldCheck} from "lucide-react";
import {getSystemHealth,getSystemVersion} from "./services/api";

export default function App(){
 const [health,setHealth]=useState({loading:true,error:"",data:null});
 const [version,setVersion]=useState(null);
 useEffect(()=>{
  Promise.all([getSystemHealth(),getSystemVersion()])
   .then(([data,v])=>{setHealth({loading:false,error:"",data});setVersion(v);})
   .catch(()=>setHealth({loading:false,error:"API bağlantısı kurulamadı. Backend servisinin çalıştığını kontrol edin.",data:null}));
 },[]);
 return <main className="shell">
  <header className="topbar"><a className="brand" href="/"><span className="brand-mark"><Disc3 size={22}/></span><span>NOKTASIZ <b>STÜDYO</b></span></a><span className="environment">FOUNDATION v0.1</span></header>
  <section className="hero">
   <div className="eyebrow"><span className="pulse"/> INDEPENDENT ARTIST PLATFORM</div>
   <h1>Müziğinin kontrolü<br/><span>sende.</span></h1>
   <p>Dağıtım, sanatçı yönetimi ve kariyer takibi için tek merkez.</p>
   <div className="status-card"><div className="status-icon"><Activity size={20}/></div><div className="status-copy"><strong>Platform altyapısı</strong><small>{health.loading?"Bağlantı kontrol ediliyor…":health.error||"Servis ve veritabanı kontrolü tamamlandı."}</small></div><span className={health.loading?"status-wait":health.data?"status-good":"status-bad"}>{health.loading?"KONTROL":health.data?"ÇALIŞIYOR":"BAĞLANTI YOK"}</span></div>
   <div className="feature-grid">
    <article><Music2/><strong>Müzik kataloğu</strong><span>Şarkılarını tek yerde yönet.</span></article>
    <article><Radio/><strong>Dağıtım merkezi</strong><span>Platform durumlarını takip et.</span></article>
    <article><ShieldCheck/><strong>Şeffaf altyapı</strong><span>Veri ve gelir güvenliği önceliği.</span></article>
   </div>
   <footer>{version?.name||"NOKTASIZ STÜDYO"} · {version?.version||"0.1.0"} · İlk altyapı sürümü</footer>
  </section>
 </main>;
}
