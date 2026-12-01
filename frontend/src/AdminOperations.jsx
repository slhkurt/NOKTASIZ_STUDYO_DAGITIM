import { useEffect, useState } from "react";
import { Activity, AlertTriangle, Database, HardDrive, RefreshCw, ShieldCheck } from "lucide-react";
import { getAdminOperationsOverview } from "./services/api";

const explain = (error) => error?.response?.data?.detail || error?.message || "Operasyon verileri alınamadı.";

function bytes(value) {
  if (value == null) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let size = value, index = 0;
  while (size >= 1024 && index < units.length - 1) { size /= 1024; index += 1; }
  return `${size.toFixed(index ? 1 : 0)} ${units[index]}`;
}

export default function AdminOperations({ user, onLogout }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function load() {
    setBusy(true); setError("");
    try { setData(await getAdminOperationsOverview()); }
    catch (err) { setError(explain(err)); }
    finally { setBusy(false); }
  }
  useEffect(() => { load(); }, []);
  const media = data?.storage?.media;
  const backup = data?.backups;
  return <main className="shell admin-console operations-console">
    <header className="topbar">
      <a className="brand" href="/"><span className="brand-mark"><Activity size={22}/></span><span>NOKTASIZ <b>STÜDYO</b></span></a>
      <div className="user-menu"><span>{user.email} · Yönetici</span><button className="icon-button" onClick={onLogout}>Çıkış</button></div>
    </header>
    <section className="admin-hero">
      <p className="eyebrow">YÖNETİM · OPERASYON MERKEZİ · 3.0</p><h1>Sistem operasyonları</h1>
      <p className="muted">Servis, depolama, yedek ve dahili dağıtım kuyruğunun salt okunur görünümü.</p>
      <button className="secondary-button" disabled={busy} onClick={load}><RefreshCw size={15}/> {busy ? "Yenileniyor…" : "Verileri yenile"}</button>
    </section>
    {error && <p className="error-text">{error}</p>}
    {!data && busy && <section className="panel"><p className="muted">Operasyon verileri yükleniyor…</p></section>}
    {data && <>
      <section className="operations-grid">
        <article className="panel operations-card"><div className="operations-card-head"><span>API</span><Activity size={18}/></div><strong className="operations-value">{data.services.api}</strong><small>Uygulama servisi</small></article>
        <article className="panel operations-card"><div className="operations-card-head"><span>Veritabanı</span><Database size={18}/></div><strong className="operations-value">{data.services.database}</strong><small>Son sorgu başarılı</small></article>
        <article className="panel operations-card"><div className="operations-card-head"><span>Dağıtım işleri</span><HardDrive size={18}/></div><strong className="operations-value">{data.distribution.total_jobs}</strong><small>{data.distribution.failed_jobs.length} başarısız iş</small></article>
        <article className="panel operations-card"><div className="operations-card-head"><span>Başarısız raporlar</span><AlertTriangle size={18}/></div><strong className="operations-value">{data.imports.failed_jobs}</strong><small>Analitik içe aktarma</small></article>
      </section>
      <section className="operations-grid operations-detail-grid">
        <article className="panel"><h2><HardDrive size={18}/> Medya depolama</h2><p className="operations-status">{media?.available ? "Bağlı" : "Erişilemiyor"}</p><div className="storage-meter"><span style={{width:`${media?.used_percent || 0}%`}}/></div><div className="operations-meta"><span>Kullanılan</span><b>{bytes(media?.used_bytes)}</b><span>Boş alan</span><b>{bytes(media?.free_bytes)}</b><span>Toplam</span><b>{bytes(media?.total_bytes)}</b></div></article>
        <article className="panel"><h2><ShieldCheck size={18}/> Yedek durumu</h2><p className={`operations-status ${backup?.status === "present" ? "is-ok" : "is-warning"}`}>{backup?.status || "Bilinmiyor"}</p><div className="operations-meta"><span>Yaş</span><b>{backup?.age_seconds == null ? "—" : `${Math.floor(backup.age_seconds / 3600)} sa`}</b><span>HMAC dosyası</span><b>{backup?.hmac_sidecar_present ? "Mevcut" : "Yok"}</b><span>Boyut</span><b>{bytes(backup?.size_bytes)}</b></div><small className="helper">API yalnızca dosya varlığını ve yaşını kontrol eder; HMAC doğrulaması backup servisine aittir.</small></article>
      </section>
      <section className="panel"><div className="panel-heading"><div><span className="step">01</span><h2>Dağıtım kuyruğu</h2></div><Activity/></div>
        <div className="operations-status-list">{Object.entries(data.distribution.jobs_by_status || {}).length ? Object.entries(data.distribution.jobs_by_status).map(([status,count])=><div key={status}><span>{status}</span><b>{count}</b></div>) : <p className="muted">Henüz kuyruk işi bulunmuyor.</p>}</div>
        <h3>Son başarısız işler</h3>{data.distribution.failed_jobs.length ? <div className="operations-table">{data.distribution.failed_jobs.map(job=><div key={job.id}><b>#{job.id}</b><span>{job.status}</span><span>{job.attempt_count} deneme</span><small>{job.updated_at ? new Date(job.updated_at).toLocaleString("tr-TR") : "—"}</small></div>)}</div> : <p className="muted">Son 10 kayıt içinde başarısız iş yok.</p>}
      </section>
      <section className="panel"><div className="panel-heading"><div><span className="step">02</span><h2>Son operasyon olayları</h2></div><Activity/></div>
        {data.recent_events.length ? <div className="operations-table">{data.recent_events.map(event=><div key={event.id}><b>#{event.id}</b><span>{event.event_type}</span><span>Talep #{event.request_id}</span><small>{event.created_at ? new Date(event.created_at).toLocaleString("tr-TR") : "—"}</small></div>)}</div> : <p className="muted">Henüz operasyon olayı bulunmuyor.</p>}
      </section>
      <section className="panel operations-notes"><h2>Operasyon kapsamı ve sınırlar</h2>{data.notes.map((note,index)=><p key={index}>{note}</p>)}</section>
      <p className="distribution-disclaimer">Son kontrol: {new Date(data.checked_at_epoch * 1000).toLocaleString("tr-TR")}. Bu ekran yalnızca admin rolüne açıktır ve salt okunurdur.</p>
    </>}
    <footer>NOKTASIZ STÜDYO · OPERASYON MERKEZİ · 3.0.0</footer>
  </main>;
}
