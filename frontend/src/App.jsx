import { useEffect, useMemo, useState } from "react";
import AdminOperations from "./AdminOperations";
import { Activity, Disc3, Music2, Radio, ShieldCheck, UploadCloud, LogOut, Plus, AudioLines, Image as ImageIcon, CheckCircle2, Link2 as LinkIcon } from "lucide-react";
import { acceptSongRights, cancelDistributionRequest, createArtist, updateArtist, deleteArtist, createArtistProfile, updateArtistProfile, deleteArtistProfile, createDistributionRequest, createSmartLink, createSong, generateSeoContent, getAnalyticsOverview, listAnalyticsImports, listRevenueReports, listRoyaltyCalculations, calculateReportRoyalties, getPublicSmartLink, getDistributionIntegrationStatus, getDDEXSchemaStatus, requeueDistributionJob, getReleaseReadiness, getDistributionPackage, getDDEXErnDraft, getSongRights, listArtistProfiles, listArtists, listDistributionRequests, listPlatforms, listSongs, listSmartLinks, listSongAssets, login, logout, refreshSession, registerAccount, verifyEmail, resendVerification, requestPasswordReset, confirmPasswordReset, requestArtistVerification, setAccessToken, updatePromotionalContent, updateSong, registerSongIsrc, listSongIdentifiers, listDistributionJobs, uploadAnalyticsReport, uploadSongAsset, validateSongMetadata, listSongContributors, createSongContributor, updateSongContributor, deleteSongContributor, getSongRightsHistory, listSongRoyaltySplits, createSongRoyaltySplit, deleteSongRoyaltySplit, createRoyaltyInvitation, listRoyaltyInvitations, revokeRoyaltyInvitation, respondRoyaltyInvitation, downloadRoyaltyStatement, listSongRoyaltyDisputes, createRoyaltyDispute, getRoyaltyDispute, respondRoyaltyDispute, resolveRoyaltyDispute, withdrawRoyaltyDispute, listSongRoyaltyAgreementVersions, changePassword, exportAccountData, requestEmailChange, confirmEmailChange, createAccountDeletionRequest, getAccountDeletionRequest, cancelAccountDeletionRequest, uploadArtistImage, getArtistImage, deleteArtistImage, listAdminDeletionRequests, listAdminDeletionRequestEvents, reviewAdminDeletionRequest } from "./services/api";

const explain = (error) => error?.response?.data?.detail || error?.message || "İşlem tamamlanamadı. Lütfen tekrar deneyin.";
function AuthScreen({ onAuthenticated }) {
  const [mode,setMode]=useState("login");
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");
  async function submit(e){
    e.preventDefault();setBusy(true);setError("");setNotice("");
    try {
      if(mode==="register"){
        await registerAccount({email,password});
        setMode("login");setPassword("");
        setNotice("Hesabın oluşturuldu. Giriş yapmadan önce e-posta doğrulama bağlantısını kontrol et.");
        return;
      }
      if(mode==="forgot"){
        const result=await requestPasswordReset({email});
        setNotice(result.message);
        return;
      }
      const result=await login({email,password});
      onAuthenticated(result);
    } catch(err){setError(explain(err));}
    finally{setBusy(false);}
  }
  async function resend(){
    setBusy(true);setError("");setNotice("");
    try{const result=await resendVerification({email});setNotice(result.message);}
    catch(err){setError(explain(err));}
    finally{setBusy(false);}
  }
  const needsVerification=error.toLocaleLowerCase("tr-TR").includes("doğrula");
  return <section className="auth-card">
    <div className="auth-symbol"><Disc3 size={27}/></div>
    <p className="eyebrow">SANATÇI HESABI</p><h1>{mode==="login"?"Tekrar hoş geldin.":mode==="register"?"Hesabını oluştur.":"Şifreni yenile."}</h1>
    <p className="muted">{mode==="login"?"Stüdyo alanına giriş yap.":mode==="register"?"Ücretsiz sanatçı hesabını oluştur ve kataloğunu yönet.":"E-posta adresini gir; hesabın kayıtlıysa sıfırlama bağlantısı gönderilir."}</p>
    <form onSubmit={submit} className="form-stack">
      <label>E-posta<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="ornek@eposta.com"/></label>
      {mode!=="forgot"&&<label>Şifre<input type="password" autoComplete={mode==="login"?"current-password":"new-password"} minLength="12" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="En az 12 karakter"/></label>}
      {error&&<p className="error-text">{error}</p>}
      {notice&&<p className="success-text">{notice}</p>}
      <button className="primary-button" disabled={busy}>{busy?"İşleniyor…":mode==="login"?"Giriş yap":mode==="register"?"Ücretsiz hesap oluştur":"Sıfırlama bağlantısı gönder"}</button>
    </form>
    {needsVerification&&<button className="text-button" disabled={busy||!email} onClick={resend}>Doğrulama e-postasını yeniden gönder</button>}
    {mode==="login"&&<button className="text-button" onClick={()=>{setMode("forgot");setError("");setNotice("");}}>Şifremi unuttum</button>}
    <button className="text-button" onClick={()=>{setMode(mode==="login"?"register":"login");setError("");setNotice("");setPassword("");}}>{mode==="login"?"Hesabın yok mu? Ücretsiz kayıt ol":"Giriş ekranına dön"}</button>
  </section>;
}

function AccountActionScreen({mode,token}){
 const [password,setPassword]=useState("");
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [notice,setNotice]=useState("");
 async function verify(){
  setBusy(true);setError("");setNotice("");
  try{const result=mode==="email-change"?await confirmEmailChange({token}):await verifyEmail({token});setNotice(result.message);}
  catch(e){setError(explain(e));}
  finally{setBusy(false);}
 }
 async function reset(e){
  e.preventDefault();setBusy(true);setError("");setNotice("");
  try{const result=await confirmPasswordReset({token,new_password:password});setNotice(result.message);setPassword("");}
  catch(e){setError(explain(e));}
  finally{setBusy(false);}
 }
 return <main className="shell"><header className="topbar"><a className="brand" href="/"><span className="brand-mark"><Disc3 size={22}/></span><span>NOKTASIZ <b>STÜDYO</b></span></a><span className="environment">ACCOUNT SECURITY</span></header>
  <section className="auth-card"><div className="auth-symbol"><ShieldCheck size={27}/></div><p className="eyebrow">HESAP GÜVENLİĞİ</p>
   <h1>{mode==="verify"?"E-posta adresini doğrula":mode==="email-change"?"Yeni e-posta adresini doğrula":"Yeni şifre belirle"}</h1>
   <p className="muted">{mode==="verify"?"Hesabının e-posta adresini doğrulamak için devam et.":mode==="email-change"?"Yeni e-posta adresini doğrulayıp hesabına bağlamak için devam et.":"Yeni şifren en az 12 karakter olmalıdır."}</p>
   {mode==="reset"&&<form className="form-stack" onSubmit={reset}><label>Yeni şifre<input type="password" minLength="12" required value={password} onChange={e=>setPassword(e.target.value)} autoComplete="new-password"/></label><button className="primary-button" disabled={busy}>{busy?"Kaydediliyor…":"Şifremi yenile"}</button></form>}
   {(mode==="verify"||mode==="email-change")&&<button className="primary-button" disabled={busy||!token} onClick={verify}>{busy?"Doğrulanıyor…":mode==="email-change"?"Yeni e-postamı doğrula":"E-postamı doğrula"}</button>}
   {error&&<p className="error-text">{error}</p>}{notice&&<p className="success-text">{notice}</p>}
   <a className="text-button" href="/">Giriş ekranına dön</a>
  </section></main>;
}

function Studio({user,onLogout}){
 const [artists,setArtists]=useState([]),[songs,setSongs]=useState([]),[selectedArtist,setSelectedArtist]=useState(""),[selectedSong,setSelectedSong]=useState("");
 const [assets,setAssets]=useState([]),[artistName,setArtistName]=useState(""),[songTitle,setSongTitle]=useState("");
 const [artistDetails,setArtistDetails]=useState({stage_name:"",biography:"",genre:"",country:"",language:""}),[editingProfileId,setEditingProfileId]=useState(null),[editingProfileUrl,setEditingProfileUrl]=useState("");
 const [metadata,setMetadata]=useState({title:"",alternate_title:"",genre:"",subgenre:"",language:"tr",release_date:"",composer:"",lyricist:"",producer:"",label:"",copyright_owner:"",phonogram_copyright:"",copyright_notice:"",version:"",isrc:"",lyrics:"",explicit:false});
 const [rights,setRights]=useState({owner_confirmation:false,distribution_permission:false,samples_cleared:false,beats_licensed:false});
 const [contributors,setContributors]=useState([]),[newContributor,setNewContributor]=useState({name:"",role:"performer",sort_order:0}),[rightsHistory,setRightsHistory]=useState([]);
 const [royaltySplits,setRoyaltySplits]=useState([]),[newSplit,setNewSplit]=useState({beneficiary_name:"",role:"producer",share_percent:""});
 const [royaltyInvitations,setRoyaltyInvitations]=useState([]),[newRoyaltyInvite,setNewRoyaltyInvite]=useState({invited_email:"",beneficiary_name:"",role:"producer",share_percent:""}),[latestInvitationUrl,setLatestInvitationUrl]=useState("");
 const [royaltyDisputes,setRoyaltyDisputes]=useState([]),[newDispute,setNewDispute]=useState({split_id:"",subject:"",description:""}),[selectedDispute,setSelectedDispute]=useState(null),[disputeMessage,setDisputeMessage]=useState(""),[disputeResolution,setDisputeResolution]=useState("");
 const [royaltyAgreementVersions,setRoyaltyAgreementVersions]=useState([]);
 const [royaltyInviteToken,setRoyaltyInviteToken]=useState(()=>new URLSearchParams(window.location.search).get("royalty_invite")||"");
 const [validation,setValidation]=useState(null);
 const [platforms,setPlatforms]=useState([]),[selectedPlatforms,setSelectedPlatforms]=useState([]),[distributionRequests,setDistributionRequests]=useState([]),[integrationStatus,setIntegrationStatus]=useState(null),[ddexSchemaStatus,setDdexSchemaStatus]=useState(null);
 const [releaseReadiness,setReleaseReadiness]=useState(null);
 const [identifierSource,setIdentifierSource]=useState("artist"),[identifierHistory,setIdentifierHistory]=useState([]),[queueJobs,setQueueJobs]=useState({});
 const [reportFile,setReportFile]=useState(null),[reportPlatform,setReportPlatform]=useState("spotify"),[analyticsOverview,setAnalyticsOverview]=useState(null),[importJob,setImportJob]=useState(null),[importJobs,setImportJobs]=useState([]),[revenueReports,setRevenueReports]=useState([]),[royaltyCalculations,setRoyaltyCalculations]=useState([]);
 const [artistProfiles,setArtistProfiles]=useState([]),[profilePlatform,setProfilePlatform]=useState("spotify"),[profileUrl,setProfileUrl]=useState("");
 const [seoPlan,setSeoPlan]=useState(null),[seoLanguage,setSeoLanguage]=useState("tr");
 const [smartLinks,setSmartLinks]=useState([]),[smartDestinations,setSmartDestinations]=useState({spotify:"",apple_music:"",youtube_music:"",tiktok:"",meta:""});
 const [audio,setAudio]=useState(null),[cover,setCover]=useState(null),[audioProgress,setAudioProgress]=useState(0),[coverProgress,setCoverProgress]=useState(0);
 const [busy,setBusy]=useState(false),[notice,setNotice]=useState(""),[error,setError]=useState("");
 const [accountPassword,setAccountPassword]=useState({current_password:"",new_password:""}),[accountBusy,setAccountBusy]=useState(false);
 const [emailChange,setEmailChange]=useState({new_email:"",current_password:""}),[deletionRequest,setDeletionRequest]=useState(null),[deletionForm,setDeletionForm]=useState({current_password:"",confirmation:"",reason:""}),[artistImageUrl,setArtistImageUrl]=useState("");
 async function load(){
   const [a,s]=await Promise.all([listArtists(),listSongs()]);
   setArtists(a);setSongs(s);
   setSelectedArtist(current=>current||String(a[0]?.id||""));
   setSelectedSong(current=>current||String(s[0]?.id||""));
 }
 useEffect(()=>{load().catch(e=>setError(explain(e)));loadDeletionRequest();listPlatforms().then(setPlatforms).catch(e=>setError(explain(e)));getDistributionIntegrationStatus().then(setIntegrationStatus).catch(()=>{});getDDEXSchemaStatus().then(setDdexSchemaStatus).catch(()=>{});listDistributionRequests().then(setDistributionRequests).catch(()=>{});getAnalyticsOverview().then(setAnalyticsOverview).catch(()=>{});listAnalyticsImports().then(setImportJobs).catch(()=>{});listRevenueReports().then(setRevenueReports).catch(()=>{});listRoyaltyCalculations().then(setRoyaltyCalculations).catch(()=>{});listArtistProfiles().then(setArtistProfiles).catch(()=>{});listSmartLinks().then(setSmartLinks).catch(()=>{});},[]);
 useEffect(()=>{
  if(!selectedSong){setAssets([]);setValidation(null);return;}
  listSongAssets(selectedSong).then(setAssets).catch(()=>setAssets([]));
  const current=songs.find(s=>String(s.id)===String(selectedSong));
  if(current){setMetadata({title:current.title||"",alternate_title:current.alternate_title||"",genre:current.genre||"",subgenre:current.subgenre||"",language:current.language||"tr",release_date:current.release_date||"",composer:current.composer||"",lyricist:current.lyricist||"",producer:current.producer||"",label:current.label||"",copyright_owner:current.copyright_owner||"",phonogram_copyright:current.phonogram_copyright||"",copyright_notice:current.copyright_notice||"",version:current.version||"",isrc:current.isrc||"",lyrics:current.lyrics||"",explicit:!!current.explicit});listSongIdentifiers(current.id).then(setIdentifierHistory).catch(()=>setIdentifierHistory([]));}
  getSongRights(selectedSong).then(()=>setRights({owner_confirmation:true,distribution_permission:true,samples_cleared:true,beats_licensed:true})).catch(()=>setRights({owner_confirmation:false,distribution_permission:false,samples_cleared:false,beats_licensed:false}));
  listSongContributors(selectedSong).then(setContributors).catch(()=>setContributors([]));
  getSongRightsHistory(selectedSong).then(setRightsHistory).catch(()=>setRightsHistory([]));
  listSongRoyaltySplits(selectedSong).then(setRoyaltySplits).catch(()=>setRoyaltySplits([]));
  listRoyaltyInvitations(selectedSong).then(setRoyaltyInvitations).catch(()=>setRoyaltyInvitations([]));
  listSongRoyaltyDisputes(selectedSong).then(setRoyaltyDisputes).catch(()=>setRoyaltyDisputes([]));
  setSelectedDispute(null);
  setValidation(null);setReleaseReadiness(null);
 },[selectedSong,songs]);
 useEffect(()=>{if(!selectedSong){setRoyaltyAgreementVersions([]);return;}listSongRoyaltyAgreementVersions(selectedSong).then(setRoyaltyAgreementVersions).catch(()=>setRoyaltyAgreementVersions([]));},[selectedSong,royaltySplits,royaltyInvitations]);
 const selected=useMemo(()=>songs.find(s=>String(s.id)===String(selectedSong)),[songs,selectedSong]);
 const selectedArtistRecord=useMemo(()=>artists.find(a=>String(a.id)===String(selectedArtist)),[artists,selectedArtist]);
 useEffect(()=>{if(selectedArtistRecord)setArtistDetails({stage_name:selectedArtistRecord.stage_name||"",biography:selectedArtistRecord.biography||"",genre:selectedArtistRecord.genre||"",country:selectedArtistRecord.country||"",language:selectedArtistRecord.language||""});else setArtistDetails({stage_name:"",biography:"",genre:"",country:"",language:""});},[selectedArtistRecord]);
 async function addArtist(e){
  e.preventDefault();setBusy(true);setError("");setNotice("");
  try{const a=await createArtist({stage_name:artistName});setArtistName("");await load();setSelectedArtist(String(a.id));setNotice("Sanatçı profili oluşturuldu.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function saveArtistDetails(e){
  e.preventDefault();if(!selectedArtist)return;setBusy(true);setError("");setNotice("");
  try{const updated=await updateArtist(selectedArtist,{...artistDetails,biography:artistDetails.biography.trim()||null,genre:artistDetails.genre.trim()||null,country:artistDetails.country.trim().toUpperCase()||null,language:artistDetails.language.trim()||null});setArtists(current=>current.map(item=>item.id===updated.id?updated:item));setNotice("Sanatçı profili güncellendi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function removeArtist(){
  if(!selectedArtist||!window.confirm("Bu sanatçı profilini silmek istiyor musun? İlişkili şarkı kataloğu ve bağlı kayıtlar da silinebilir. Bu işlem geri alınamaz."))return;
  setBusy(true);setError("");setNotice("");
  try{await deleteArtist(selectedArtist);const remaining=await listArtists();setArtists(remaining);setSelectedArtist(String(remaining[0]?.id||""));setNotice("Sanatçı profili silindi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function savePlatformProfile(profileId){
  setBusy(true);setError("");setNotice("");
  try{await updateArtistProfile(profileId,{profile_url:editingProfileUrl});setArtistProfiles(await listArtistProfiles());setEditingProfileId(null);setEditingProfileUrl("");setNotice("Platform profili güncellendi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function removePlatformProfile(profileId){
  if(!window.confirm("Bu platform profil bağlantısını silmek istiyor musun?"))return;
  setBusy(true);setError("");setNotice("");
  try{await deleteArtistProfile(profileId);setArtistProfiles(await listArtistProfiles());setNotice("Platform profili silindi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function addSong(e){
  e.preventDefault();setBusy(true);setError("");setNotice("");
  try{const s=await createSong({artist_id:Number(selectedArtist),title:songTitle});setSongTitle("");await load();setSelectedSong(String(s.id));setNotice("Şarkı taslağı oluşturuldu. Şimdi master ve kapak dosyalarını yükleyebilirsin.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function saveMetadata(e){
  e.preventDefault();if(!selectedSong)return;setBusy(true);setError("");setNotice("");
  try{const {isrc,...songMetadata}=metadata;const saved=await updateSong(selectedSong,{...songMetadata,release_date:metadata.release_date||null});if(isrc.trim()&&isrc.trim().toUpperCase()!==saved.isrc){await registerSongIsrc(selectedSong,{value:isrc.trim().toUpperCase(),source:identifierSource});}const refreshed=await listSongs();setSongs(refreshed);const latest=refreshed.find(s=>String(s.id)===String(selectedSong));if(latest)setMetadata(prev=>({...prev,isrc:latest.isrc||""}));setIdentifierHistory(await listSongIdentifiers(selectedSong));setNotice("Şarkı metadata bilgileri ve varsa ISRC kaydı güncellendi. ISRC tahsis doğrulaması ayrıca gereklidir.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function saveRights(){
  if(!selectedSong)return;setBusy(true);setError("");setNotice("");
  try{await acceptSongRights(selectedSong,{...rights,contract_version:"draft-0.1"});setNotice("Telif beyanı kaydedildi. Bu kayıt hukuki belge incelemesinin yerine geçmez.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function addContributor(e){
  e.preventDefault();if(!selectedSong||!newContributor.name.trim())return;setBusy(true);setError("");setNotice("");
  try{await createSongContributor(selectedSong,{...newContributor,name:newContributor.name.trim()});setContributors(await listSongContributors(selectedSong));setNewContributor({name:"",role:"performer",sort_order:0});setNotice("Katkıcı kredisi eklendi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function saveContributor(item){
  setBusy(true);setError("");setNotice("");
  try{await updateSongContributor(selectedSong,item.id,{name:item.name.trim(),role:item.role,sort_order:item.sort_order});setContributors(await listSongContributors(selectedSong));setNotice("Katkıcı bilgisi güncellendi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function removeContributor(id){
  setBusy(true);setError("");setNotice("");
  try{await deleteSongContributor(selectedSong,id);setContributors(await listSongContributors(selectedSong));setNotice("Katkıcı kaydı silindi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function addRoyaltySplit(e){
  e.preventDefault();if(!selectedSong||!newSplit.beneficiary_name.trim())return;
  const percent=Number(newSplit.share_percent);if(!Number.isFinite(percent)||percent<=0||percent>100){setError("Pay oranı %0 ile %100 arasında olmalıdır.");return;}
  setBusy(true);setError("");setNotice("");
  try{await createSongRoyaltySplit(selectedSong,{beneficiary_name:newSplit.beneficiary_name.trim(),role:newSplit.role,share_bps:Math.round(percent*100)});setRoyaltySplits(await listSongRoyaltySplits(selectedSong));setNewSplit({beneficiary_name:"",role:"producer",share_percent:""});setNotice("Gelir paylaşım oranı kaydedildi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function sendRoyaltyInvitation(e){
  e.preventDefault();if(!selectedSong)return;
  const percent=Number(newRoyaltyInvite.share_percent);
  if(!Number.isFinite(percent)||percent<=0||percent>100){setError("Davet payı %0 ile %100 arasında olmalıdır.");return;}
  setBusy(true);setError("");setNotice("");
  try{
   const result=await createRoyaltyInvitation(selectedSong,{invited_email:newRoyaltyInvite.invited_email.trim(),beneficiary_name:newRoyaltyInvite.beneficiary_name.trim(),role:newRoyaltyInvite.role,share_bps:Math.round(percent*100)});
   setRoyaltyInvitations(await listRoyaltyInvitations(selectedSong));
   setNewRoyaltyInvite({invited_email:"",beneficiary_name:"",role:"producer",share_percent:""});
   setNotice(result.email_sent?"Davet e-postası gönderildi.":"SMTP yapılandırılmadığı için e-posta gönderilemedi; davet bağlantısını aşağıdan paylaşabilirsin.");
   if(result.invitation_url) setLatestInvitationUrl(result.invitation_url);
  }catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function cancelRoyaltyInvitation(id){
  setBusy(true);setError("");setNotice("");
  try{await revokeRoyaltyInvitation(selectedSong,id);setRoyaltyInvitations(await listRoyaltyInvitations(selectedSong));setNotice("Bekleyen davet iptal edildi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function decideRoyaltyInvitation(decision){
  setBusy(true);setError("");setNotice("");
  try{const result=await respondRoyaltyInvitation({token:royaltyInviteToken,decision});setNotice(result.message);setRoyaltyInviteToken("");window.history.replaceState({}, "", window.location.pathname);if(selectedSong){setRoyaltySplits(await listSongRoyaltySplits(selectedSong));setRoyaltyInvitations(await listRoyaltyInvitations(selectedSong));}}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }

 async function openRoyaltyDispute(e){
  e.preventDefault();if(!selectedSong)return;setBusy(true);setError("");setNotice("");
  try{await createRoyaltyDispute(selectedSong,{split_id:newDispute.split_id?Number(newDispute.split_id):null,subject:newDispute.subject.trim(),description:newDispute.description.trim()});setRoyaltyDisputes(await listSongRoyaltyDisputes(selectedSong));setNewDispute({split_id:"",subject:"",description:""});setNotice("Uyuşmazlık kaydı açıldı ve işlem geçmişine eklendi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function inspectRoyaltyDispute(id){setBusy(true);setError("");try{setSelectedDispute(await getRoyaltyDispute(id));setDisputeMessage("");setDisputeResolution("");}catch(e){setError(explain(e));}finally{setBusy(false);}}
 async function submitDisputeResponse(){if(!selectedDispute||!disputeMessage.trim())return;setBusy(true);setError("");try{await respondRoyaltyDispute(selectedDispute.id,disputeMessage.trim());await inspectRoyaltyDispute(selectedDispute.id);setRoyaltyDisputes(await listSongRoyaltyDisputes(selectedSong));setNotice("Uyuşmazlık yanıtı kaydedildi.");}catch(e){setError(explain(e));}finally{setBusy(false);}}
 async function submitDisputeResolution(){if(!selectedDispute||!disputeResolution.trim())return;setBusy(true);setError("");try{await resolveRoyaltyDispute(selectedDispute.id,disputeResolution.trim());await inspectRoyaltyDispute(selectedDispute.id);setRoyaltyDisputes(await listSongRoyaltyDisputes(selectedSong));setNotice("Uyuşmazlık sonucu kaydedildi.");}catch(e){setError(explain(e));}finally{setBusy(false);}}
 async function withdrawDispute(){if(!selectedDispute)return;setBusy(true);setError("");try{await withdrawRoyaltyDispute(selectedDispute.id);setSelectedDispute(null);setRoyaltyDisputes(await listSongRoyaltyDisputes(selectedSong));setNotice("Uyuşmazlık geri çekildi.");}catch(e){setError(explain(e));}finally{setBusy(false);}}

 async function removeRoyaltySplit(id){
  setBusy(true);setError("");setNotice("");
  try{await deleteSongRoyaltySplit(selectedSong,id);setRoyaltySplits(await listSongRoyaltySplits(selectedSong));setNotice("Gelir paylaşım kaydı silindi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function checkMetadata(){
  if(!selectedSong)return;setBusy(true);setError("");
  try{setValidation(await validateSongMetadata(selectedSong));}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }




 async function makeSmartLink(){
  if(!selectedSong)return;setBusy(true);setError("");setNotice("");
  const destinations=Object.fromEntries(Object.entries(smartDestinations).filter(([,url])=>url.trim()));
  try{await createSmartLink({song_id:Number(selectedSong),destinations});setSmartLinks(await listSmartLinks());setSmartDestinations({spotify:"",apple_music:"",youtube_music:"",tiktok:"",meta:""});setNotice("Smart Link oluşturuldu. Bağlantı ve QR kodu paylaşabilirsin.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function generateSeo(){
  if(!selectedSong)return;setBusy(true);setError("");setNotice("");
  try{setSeoPlan(await generateSeoContent({song_id:Number(selectedSong),language:seoLanguage}));setNotice("Tanıtım içerikleri yerel şablonlarla oluşturuldu. İçerikleri düzenleyip kopyalayabilirsin.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function saveSeoContent(contentId,body){
  setBusy(true);setError("");
  try{const updated=await updatePromotionalContent(contentId,body);setSeoPlan(prev=>({...prev,contents:prev.contents.map(item=>item.id===contentId?{...item,body:updated.body}:item)}));setNotice("Tanıtım metni kaydedildi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function copyText(value){
  try{await navigator.clipboard.writeText(value);setNotice("Metin panoya kopyalandı.");}
  catch(e){setError("Panoya kopyalama başarısız. Metni seçerek kopyalayabilirsin.");}
 }
 async function addArtistProfile(e){
  e.preventDefault();if(!selectedArtist)return;setBusy(true);setError("");setNotice("");
  try{await createArtistProfile({artist_id:Number(selectedArtist),platform_code:profilePlatform,profile_url:profileUrl});setProfileUrl("");setArtistProfiles(await listArtistProfiles());setNotice("Sanatçı platform profili kaydedildi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function verifyArtistProfile(profileId){
  setBusy(true);setError("");setNotice("");
  try{const result=await requestArtistVerification(profileId);setArtistProfiles(await listArtistProfiles());setNotice(result.message);}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function importReport(){
  if(!reportFile)return;setBusy(true);setError("");setNotice("");
  try{const job=await uploadAnalyticsReport(reportPlatform,reportFile);setImportJob(job);setReportFile(null);setAnalyticsOverview(await getAnalyticsOverview());setImportJobs(await listAnalyticsImports());setRevenueReports(await listRevenueReports());setNotice("Rapor içe aktarma işlemi tamamlandı. Satır sonuçlarını kontrol et.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function calculateRoyalties(reportId){
  setBusy(true);setError("");setNotice("");
  try{const result=await calculateReportRoyalties(reportId);setRoyaltyCalculations(await listRoyaltyCalculations());setRevenueReports(await listRevenueReports());setNotice("Komisyon ve sanatçı payı tahmini kaydedildi. Bu kayıt ödeme talimatı veya kesinleşmiş hakediş değildir.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function exportRoyaltyStatement(calculationId){
  setBusy(true);setError("");setNotice("");
  try{
   const blob=await downloadRoyaltyStatement(calculationId);
   const url=URL.createObjectURL(blob);const link=document.createElement("a");
   link.href=url;link.download=`noktasiz-royalty-statement-${calculationId}.csv`;
   document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
   setNotice("Tahmini hakediş dökümü CSV olarak indirildi.");
  }catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function checkReleaseReadiness(){
  if(!selectedSong)return;setBusy(true);setError("");setNotice("");
  try{const result=await getReleaseReadiness(selectedSong);setReleaseReadiness(result);setNotice(result.ready?"Yayın kontrolü tamamlandı. İç dağıtım paketi hazırlanabilir.":"Yayın kontrolü tamamlandı. Eksik alanları ve uyarıları incele.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function showDistributionJobs(requestId){setBusy(true);setError("");try{const jobs=await listDistributionJobs(requestId);setQueueJobs(prev=>({...prev,[requestId]:jobs}));}catch(e){setError(explain(e));}finally{setBusy(false);}}
 async function retryPreflightJob(requestId,jobId){setBusy(true);setError("");setNotice("");try{await requeueDistributionJob(requestId,jobId);const jobs=await listDistributionJobs(requestId);setQueueJobs(prev=>({...prev,[requestId]:jobs}));setNotice("İş iç DDEX ön kontrol kuyruğuna yeniden alındı.");}catch(e){setError(explain(e));}finally{setBusy(false);}}
 async function downloadDeliveryPackage(requestId){
  setBusy(true);setError("");setNotice("");
  try{
   const manifest=await getDistributionPackage(requestId);
   const blob=new Blob([JSON.stringify(manifest,null,2)],{type:"application/json"});
   const url=URL.createObjectURL(blob);const link=document.createElement("a");
   link.href=url;link.download=`noktasiz-delivery-manifest-${requestId}.json`;
   document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
   setNotice("İç dağıtım metadata manifesti indirildi. Bu dosya DDEX ERN mesajı değildir ve platforma teslimat yapmaz.");
  }catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function downloadDDEXDraft(requestId){
  setBusy(true);setError("");setNotice("");
  try{
   const blob=await getDDEXErnDraft(requestId);
   const url=URL.createObjectURL(blob);const link=document.createElement("a");
   link.href=url;link.download=`noktasiz-ern-draft-${requestId}.xml`;
   document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
   setNotice("DDEX ERN XML taslağı indirildi. XSD doğrulaması ve DSP teslimatı yapılmış değildir.");
  }catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function submitDistribution(){
  if(!selected||!selectedPlatforms.length)return;setBusy(true);setError("");setNotice("");
  try{await createDistributionRequest({artist_id:selected.artist_id,song_id:selected.id,platform_codes:selectedPlatforms,idempotency_key:crypto.randomUUID()});setDistributionRequests(await listDistributionRequests());setNotice("Talebin NOKTASIZ iç inceleme kuyruğuna alındı. Henüz harici müzik platformlarına teslim edilmedi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }
 async function cancelDistribution(id){
  setBusy(true);setError("");setNotice("");
  try{await cancelDistributionRequest(id);setDistributionRequests(await listDistributionRequests());setNotice("İç incelemedeki dağıtım talebi iptal edildi.");}
  catch(e){setError(explain(e));}finally{setBusy(false);}
 }

 async function sendFile(kind,file){
  if(!selectedSong||!file)return;
  setBusy(true);setError("");setNotice("");
  const progress=kind==="audio"?setAudioProgress:setCoverProgress;
  progress(0);
  try{await uploadSongAsset(kind,selectedSong,file,progress);setNotice(kind==="audio"?"Ses dosyası güvenli şekilde kaydedildi.":"Kapak görseli doğrulandı ve JPEG olarak kaydedildi.");if(kind==="audio")setAudio(null);else setCover(null);setAssets(await listSongAssets(selectedSong));}
  catch(e){setError(explain(e));}
  finally{setBusy(false);}
 }
 const assetByKind=Object.fromEntries(assets.map(a=>[a.kind,a]));
 return <div className="studio">
  <header className="topbar"><a className="brand" href="/"><span className="brand-mark"><Disc3 size={22}/></span><span>NOKTASIZ <b>STÜDYO</b></span></a><div className="user-menu"><span>{user?.email}</span>{user?.role==="admin"&&<a className="admin-nav-link" href="/admin/deletion-requests">Yönetim</a>}<button className="icon-button" onClick={onLogout} title="Çıkış yap"><LogOut size={17}/></button></div></header>
  {royaltyInviteToken&&<section className="royalty-invite-consent"><div><p className="eyebrow">İŞ BİRLİKÇİ DAVETİ</p><h2>Telif payı daveti</h2><p>Bu daveti kabul ederseniz hesabınızda pay kaydı oluşturulur. Devam etmek için davet e-postasıyla aynı doğrulanmış hesapta oturum açmış olmalısınız.</p></div><div className="consent-actions"><button className="primary-button" disabled={busy} onClick={()=>decideRoyaltyInvitation("accept")}>Payı kabul et</button><button className="secondary-button" disabled={busy} onClick={()=>decideRoyaltyInvitation("reject")}>Reddet</button></div></section>}
  <section className="welcome"><div><p className="eyebrow">SANATÇI ÇALIŞMA ALANI · 2.6</p><h1>Stüdyona hoş geldin.</h1><p className="muted">Sanatçı profillerini, şarkı taslaklarını ve master dosyalarını yönet.</p></div><span className="live-chip"><i/> GÜVENLİ DOSYA ALTYAPISI</span></section>
  {error&&<div className="alert alert-error">{error}</div>}{notice&&<div className="alert alert-success"><CheckCircle2 size={17}/>{notice}</div>}
  <section className="panel account-tools"><div className="panel-heading"><div><span className="step">00</span><h2>Hesap güvenliği ve verilerim</h2></div><ShieldCheck/></div><div className="account-tools-grid"><form className="form-stack" onSubmit={submitPasswordChange}><h3>Şifre değiştir</h3><label>Mevcut şifre<input type="password" autoComplete="current-password" required value={accountPassword.current_password} onChange={e=>setAccountPassword(v=>({...v,current_password:e.target.value}))}/></label><label>Yeni şifre<input type="password" autoComplete="new-password" minLength="12" required value={accountPassword.new_password} onChange={e=>setAccountPassword(v=>({...v,new_password:e.target.value}))} placeholder="En az 12 karakter"/></label><button className="primary-button" disabled={accountBusy||!accountPassword.current_password||accountPassword.new_password.length<12}>{accountBusy?"İşleniyor…":"Şifreyi güncelle"}</button><p className="helper">Şifre değişiminden sonra tüm oturumlar kapatılır.</p></form><div className="account-export"><h3>Hesap verilerimi dışa aktar</h3><p className="muted">Sanatçı profillerin, şarkı kataloğun, telif ve hak kayıtların, dağıtım iş akışların, akıllı bağlantıların, SEO içeriklerin ve raporların JSON formatında indirilir.</p><button className="secondary-button" type="button" disabled={accountBusy} onClick={downloadMyData}>Verilerimi indir</button><p className="helper">Şifreler, oturum anahtarları, davet tokenları ve özel depolama yolları dışarı aktarılmaz.</p></div></div><div className="account-lifecycle-grid"><form className="form-stack" onSubmit={submitEmailChange}><h3>E-posta adresini değiştir</h3><label>Yeni e-posta<input type="email" required value={emailChange.new_email} onChange={e=>setEmailChange(v=>({...v,new_email:e.target.value}))}/></label><label>Mevcut şifre<input type="password" required value={emailChange.current_password} onChange={e=>setEmailChange(v=>({...v,current_password:e.target.value}))}/></label><button className="primary-button" disabled={accountBusy||!emailChange.new_email||!emailChange.current_password}>Doğrulama bağlantısı gönder</button><p className="helper">Adres yalnızca yeni e-postaya gönderilen bağlantı açıldığında değişir. Onaydan sonra tüm oturumlar kapatılır.</p></form><div className="account-export"><h3>Hesap silme talebi</h3><p className="muted">Talep incelemeye alınır; hesap, katalog ve mali kayıtlar bu ekrandan otomatik silinmez. Hakediş/itiraz ve yasal saklama kayıtları ayrıca değerlendirilir.</p>{deletionRequest?.status==="pending_review"? <><p className="helper">Talep #{deletionRequest.id} · İncelemede</p><button type="button" className="danger-button" disabled={accountBusy} onClick={cancelDeletionRequest}>Silme talebini iptal et</button></>:<form className="form-stack" onSubmit={submitDeletionRequest}><label>Mevcut şifre<input type="password" required value={deletionForm.current_password} onChange={e=>setDeletionForm(v=>({...v,current_password:e.target.value}))}/></label><label>Onay metni: HESABIMI SİL<input required value={deletionForm.confirmation} onChange={e=>setDeletionForm(v=>({...v,confirmation:e.target.value}))} placeholder="HESABIMI SİL"/></label><label>Talep nedeni (isteğe bağlı)<textarea rows="2" maxLength="2000" value={deletionForm.reason} onChange={e=>setDeletionForm(v=>({...v,reason:e.target.value}))}/></label><button type="submit" className="danger-button" disabled={accountBusy||deletionForm.confirmation!=="HESABIMI SİL"||!deletionForm.current_password}>Hesap silme talebi oluştur</button></form>}</div></div></section><div className="workspace-grid">
   <section className="panel"><div className="panel-heading"><div><span className="step">01</span><h2>Sanatçı profili</h2></div><Music2/></div>
    <form className="inline-form" onSubmit={addArtist}><input required maxLength="120" value={artistName} onChange={e=>setArtistName(e.target.value)} placeholder="Sanatçı adın"/><button className="primary-button" disabled={busy||!artistName.trim()}><Plus size={16}/> Oluştur</button></form>
    <div className="select-wrap"><label>Aktif sanatçı</label><select value={selectedArtist} onChange={e=>setSelectedArtist(e.target.value)}><option value="">Sanatçı seç</option>{artists.map(a=><option key={a.id} value={a.id}>{a.stage_name}</option>)}</select></div>
    <p className="helper">{artists.length} sanatçı profili</p>
    {selectedArtistRecord&&<form className="artist-details-form" onSubmit={saveArtistDetails}>
     <h3>Profil bilgilerini düzenle</h3><div className="artist-avatar-editor">{artistImageUrl?<img className="artist-avatar" src={artistImageUrl} alt={selectedArtistRecord.stage_name+" profil görseli"}/>:<div className="artist-avatar-placeholder"><Music2 size={26}/></div>}<div><label className="file-picker">Profil fotoğrafı yükle<input type="file" accept="image/jpeg,image/png,image/webp" onChange={e=>changeArtistImage(e.target.files?.[0]||null)}/></label>{artistImageUrl&&<button type="button" className="text-button danger-text" disabled={accountBusy} onClick={removeArtistImage}>Fotoğrafı kaldır</button>}<small className="helper">JPG, PNG veya WEBP · En fazla 5 MB · 256×256 minimum · 512×512 olarak saklanır</small></div></div>
     <label>Sanatçı adı<input required maxLength="120" value={artistDetails.stage_name} onChange={e=>setArtistDetails(v=>({...v,stage_name:e.target.value}))}/></label>
     <label>Biyografi<textarea rows="3" maxLength="5000" value={artistDetails.biography} onChange={e=>setArtistDetails(v=>({...v,biography:e.target.value}))} placeholder="Sanatçı biyografisi"/></label>
     <div className="artist-details-grid"><label>Müzik türü<input maxLength="80" value={artistDetails.genre} onChange={e=>setArtistDetails(v=>({...v,genre:e.target.value}))} placeholder="Rap, Pop…"/></label><label>Ülke kodu<input maxLength="2" value={artistDetails.country} onChange={e=>setArtistDetails(v=>({...v,country:e.target.value.toUpperCase()}))} placeholder="TR"/></label><label>Dil<input maxLength="10" value={artistDetails.language} onChange={e=>setArtistDetails(v=>({...v,language:e.target.value}))} placeholder="tr"/></label></div>
     <div className="artist-profile-actions"><button className="primary-button" disabled={busy||!artistDetails.stage_name.trim()}>Profili kaydet</button><button className="danger-button" type="button" disabled={busy} onClick={removeArtist}>Sanatçı profilini sil</button></div>
    </form>}
   </section>
   <section className="panel"><div className="panel-heading"><div><span className="step">02</span><h2>Şarkı kataloğu</h2></div><Disc3/></div>
    <form className="inline-form" onSubmit={addSong}><input required maxLength="200" value={songTitle} onChange={e=>setSongTitle(e.target.value)} placeholder="Şarkı adı"/><button className="primary-button" disabled={busy||!selectedArtist||!songTitle.trim()}><Plus size={16}/> Ekle</button></form>
    <div className="select-wrap"><label>Dosya eklenecek şarkı</label><select value={selectedSong} onChange={e=>setSelectedSong(e.target.value)}><option value="">Şarkı seç</option>{songs.map(s=><option key={s.id} value={s.id}>{s.title} · {s.status}</option>)}</select></div>
    <p className="helper">{songs.length} şarkı taslağı</p>
   </section>
  </div>
  <section className="panel upload-panel"><div className="panel-heading"><div><span className="step">03</span><h2>Ses ve kapak yükleme</h2></div><UploadCloud/></div>
   {!selected?<div className="empty-state">Dosya yüklemek için önce bir sanatçı ve şarkı oluştur.</div>:<>
    <div className="selected-song"><div className="cover-placeholder"><Disc3 size={25}/></div><div><strong>{selected.title}</strong><small>{artists.find(a=>a.id===selected.artist_id)?.stage_name||"Sanatçı"} · Taslak</small></div></div>

    <div className="metadata-editor">
     <div className="metadata-title"><div><h3>Yayın metadata bilgileri</h3><p>Dağıtım başvurusu öncesinde eser bilgilerini tamamla.</p></div><button className="text-button" type="button" onClick={checkMetadata} disabled={busy}>Metadata kontrolü</button></div>
     <form onSubmit={saveMetadata}>
      <div className="metadata-grid">
       <label>Şarkı adı<input required maxLength="200" value={metadata.title} onChange={e=>setMetadata({...metadata,title:e.target.value})}/></label>
       <label>Alternatif ad<input value={metadata.alternate_title} onChange={e=>setMetadata({...metadata,alternate_title:e.target.value})}/></label>
       <label>Tür<input value={metadata.genre} onChange={e=>setMetadata({...metadata,genre:e.target.value})} placeholder="Rap, Pop…"/></label>
       <label>Alt tür<input value={metadata.subgenre} onChange={e=>setMetadata({...metadata,subgenre:e.target.value})}/></label>
       <label>Dil<select value={metadata.language} onChange={e=>setMetadata({...metadata,language:e.target.value})}><option value="tr">Türkçe</option><option value="en">İngilizce</option><option value="other">Diğer</option></select></label>
       <label>Yayın tarihi<input type="date" value={metadata.release_date} onChange={e=>setMetadata({...metadata,release_date:e.target.value})}/></label>
       <label>Besteci<input value={metadata.composer} onChange={e=>setMetadata({...metadata,composer:e.target.value})}/></label>
       <label>Söz yazarı<input value={metadata.lyricist} onChange={e=>setMetadata({...metadata,lyricist:e.target.value})}/></label>
       <label>Prodüktör<input value={metadata.producer} onChange={e=>setMetadata({...metadata,producer:e.target.value})}/></label>
       <label>Label<input value={metadata.label} onChange={e=>setMetadata({...metadata,label:e.target.value})}/></label>
       <label>Telif sahibi<input value={metadata.copyright_owner} onChange={e=>setMetadata({...metadata,copyright_owner:e.target.value})}/></label>
       <label>℗ sahibi<input value={metadata.phonogram_copyright} onChange={e=>setMetadata({...metadata,phonogram_copyright:e.target.value})}/></label>
       <label>© sahibi<input value={metadata.copyright_notice} onChange={e=>setMetadata({...metadata,copyright_notice:e.target.value})}/></label>
       <label>Versiyon<input value={metadata.version} onChange={e=>setMetadata({...metadata,version:e.target.value})} placeholder="Original, Remix…"/></label>
       <label>Mevcut ISRC<input value={metadata.isrc} maxLength="12" onChange={e=>setMetadata({...metadata,isrc:e.target.value.toUpperCase()})} placeholder="TRXXX2600001"/></label>
       <label>ISRC kaynağı<select value={identifierSource} onChange={e=>setIdentifierSource(e.target.value)}><option value="artist">Sanatçı</option><option value="label">Plak şirketi</option><option value="agency">Yetkili ajans</option><option value="existing_catalog">Mevcut katalog</option></select></label>
      </div>
      {identifierHistory.length>0&&<div className="identifier-history"><strong>Kimlik kayıt geçmişi</strong>{identifierHistory.map((item,index)=><small key={index}>{item.identifier_type}: {item.value} · {item.source} · {item.verification_status}</small>)}</div>}
      <label className="lyrics-label">Şarkı sözleri<textarea rows="4" value={metadata.lyrics} onChange={e=>setMetadata({...metadata,lyrics:e.target.value})} placeholder="Şarkı sözlerini buraya ekle…"/></label>
      <label className="explicit-check"><input type="checkbox" checked={metadata.explicit} onChange={e=>setMetadata({...metadata,explicit:e.target.checked})}/> Açık / explicit içerik</label>
      <button className="primary-button" disabled={busy}>Metadata bilgilerini kaydet</button>
     </form>
     <div className="rights-box"><div><strong>Telif ve dağıtım beyanı</strong><p>Sözleşme taslağı sürümü: draft-0.1 · Yayın öncesi nihai sözleşme ve hukuki onay gereklidir.</p></div>
      <label className="rights-check"><input type="checkbox" checked={rights.owner_confirmation} onChange={e=>setRights({...rights,owner_confirmation:e.target.checked})}/> Eserin hak sahibi olduğumu veya gerekli haklara sahip olduğumu beyan ederim.</label>
      <label className="rights-check"><input type="checkbox" checked={rights.distribution_permission} onChange={e=>setRights({...rights,distribution_permission:e.target.checked})}/> Eseri dijital platformlarda dağıtma yetkim olduğunu onaylarım.</label>
      <label className="rights-check"><input type="checkbox" checked={rights.samples_cleared} onChange={e=>setRights({...rights,samples_cleared:e.target.checked})}/> Kullanılan sample ve üçüncü taraf içerik izinlerinin alındığını onaylarım.</label>
      <label className="rights-check"><input type="checkbox" checked={rights.beats_licensed} onChange={e=>setRights({...rights,beats_licensed:e.target.checked})}/> Kullanılan beat ve altyapı lisanslarının dağıtıma izin verdiğini onaylarım.</label>
      <button type="button" className="secondary-button" disabled={busy||!Object.values(rights).every(Boolean)} onClick={saveRights}>Beyanları onayla ve kaydet</button>
     </div>
     <section className="credits-box">
      <div className="metadata-title"><div><h3>Katkıcı ve eser kredileri</h3><p>Besteci, söz yazarı, prodüktör ve sanatçı katkılarını ayrı ayrı kaydet.</p></div><span className="credits-count">{contributors.length} kayıt</span></div>
      <form className="contributor-add" onSubmit={addContributor}>
       <input aria-label="Katkıcı adı" placeholder="Katkıcının adı / sahne adı" maxLength="160" value={newContributor.name} onChange={e=>setNewContributor({...newContributor,name:e.target.value})} required/>
       <select aria-label="Katkı rolü" value={newContributor.role} onChange={e=>setNewContributor({...newContributor,role:e.target.value})}>
        <option value="performer">Ana sanatçı / yorumcu</option><option value="featuring">Konuk sanatçı</option><option value="composer">Besteci</option><option value="lyricist">Söz yazarı</option><option value="producer">Prodüktör</option><option value="arranger">Aranjör</option><option value="remixer">Remixer</option>
       </select><button className="secondary-button" disabled={busy}>Katkıcı ekle</button>
      </form>
      {contributors.length===0?<p className="helper">Henüz ayrı katkıcı kredisi eklenmedi. Üstteki metadata alanlarıyla birlikte burada da kredi kaydı oluşturabilirsin.</p>:contributors.map(item=><div className="contributor-row" key={item.id}>
       <input aria-label="Katkıcı adı" value={item.name} onChange={e=>setContributors(prev=>prev.map(x=>x.id===item.id?{...x,name:e.target.value}:x))}/>
       <select aria-label="Katkıcı rolü" value={item.role} onChange={e=>setContributors(prev=>prev.map(x=>x.id===item.id?{...x,role:e.target.value}:x))}>
        <option value="performer">Ana sanatçı / yorumcu</option><option value="featuring">Konuk sanatçı</option><option value="composer">Besteci</option><option value="lyricist">Söz yazarı</option><option value="producer">Prodüktör</option><option value="arranger">Aranjör</option><option value="remixer">Remixer</option>
       </select><button type="button" className="text-button" disabled={busy||!item.name.trim()} onClick={()=>saveContributor(item)}>Kaydet</button><button type="button" className="danger-text-button" disabled={busy} onClick={()=>removeContributor(item.id)}>Sil</button>
      </div>)}
     </section>
     <section className="credits-box royalty-split-box">
      <div className="metadata-title"><div><h3>Gelir paylaşım oranları</h3><p>Platform komisyonu düşüldükten sonra kalan sanatçı payı üzerinden hesaplanır.</p></div><span className="credits-count">%{(royaltySplits.reduce((sum,item)=>sum+item.share_bps,0)/100).toFixed(2)} dağıtıldı</span></div>
      <form className="contributor-add royalty-split-add" onSubmit={addRoyaltySplit}>
       <input aria-label="Hak sahibi adı" placeholder="Hak sahibi / katkıcı adı" maxLength="160" value={newSplit.beneficiary_name} onChange={e=>setNewSplit({...newSplit,beneficiary_name:e.target.value})} required/>
       <select aria-label="Hak sahibi rolü" value={newSplit.role} onChange={e=>setNewSplit({...newSplit,role:e.target.value})}><option value="composer">Besteci</option><option value="lyricist">Söz yazarı</option><option value="producer">Prodüktör</option><option value="performer">Sanatçı</option><option value="featuring">Konuk sanatçı</option><option value="arranger">Aranjör</option><option value="remixer">Remixer</option><option value="other">Diğer</option></select>
       <input aria-label="Pay yüzdesi" type="number" min="0.01" max="100" step="0.01" placeholder="Pay %" value={newSplit.share_percent} onChange={e=>setNewSplit({...newSplit,share_percent:e.target.value})} required/>
       <button className="secondary-button" disabled={busy}>Pay ekle</button>
      </form>
      {royaltySplits.length===0?<p className="helper">Pay tanımlanmadığında hesaplamadaki sanatçı payının tamamı katalog sahibine ait kabul edilir.</p>:royaltySplits.map(item=><div className="contributor-row royalty-split-row" key={item.id}><strong>{item.beneficiary_name}</strong><span>{item.role}</span><b>%{item.share_percent}</b><button type="button" className="danger-text-button" disabled={busy} onClick={()=>removeRoyaltySplit(item.id)}>Sil</button></div>)}
      <p className="helper">Kalan %{Math.max(0,100-royaltySplits.reduce((sum,item)=>sum+item.share_bps,0)/100).toFixed(2)} katalog sahibinde kalır. Bu kayıtlar hesaplama anında sabitlenir; otomatik ödeme veya hak sahipliği doğrulaması değildir.</p>
     </section>
     <section className="credits-box royalty-invitation-box">
      <div className="metadata-title"><div><h3>İş birlikçi onay davetleri</h3><p>Pay sahibi e-posta doğrulaması yapıp açıkça kabul etmeden telif paylaşımına eklenmez.</p></div><span className="credits-count">{royaltyInvitations.filter(x=>x.status==="pending").length} bekleyen</span></div>
      <form className="contributor-add royalty-invite-form" onSubmit={sendRoyaltyInvitation}>
       <input type="email" aria-label="Davet e-posta adresi" placeholder="İş birlikçinin e-posta adresi" value={newRoyaltyInvite.invited_email} onChange={e=>setNewRoyaltyInvite({...newRoyaltyInvite,invited_email:e.target.value})} required/>
       <input aria-label="İş birlikçi adı" placeholder="Ad / sahne adı" maxLength="160" value={newRoyaltyInvite.beneficiary_name} onChange={e=>setNewRoyaltyInvite({...newRoyaltyInvite,beneficiary_name:e.target.value})} required/>
       <select aria-label="Davet rolü" value={newRoyaltyInvite.role} onChange={e=>setNewRoyaltyInvite({...newRoyaltyInvite,role:e.target.value})}><option value="composer">Besteci</option><option value="lyricist">Söz yazarı</option><option value="producer">Prodüktör</option><option value="performer">Sanatçı</option><option value="featuring">Konuk sanatçı</option><option value="arranger">Aranjör</option><option value="remixer">Remixer</option><option value="other">Diğer</option></select>
       <input aria-label="Davet pay yüzdesi" type="number" min="0.01" max="100" step="0.01" placeholder="Pay %" value={newRoyaltyInvite.share_percent} onChange={e=>setNewRoyaltyInvite({...newRoyaltyInvite,share_percent:e.target.value})} required/>
       <button className="secondary-button" disabled={busy}>Onay daveti gönder</button>
      </form>
      {latestInvitationUrl&&<div className="invitation-share"><small>Son davet bağlantısı · E-posta gönderilemediyse alıcıyla güvenli kanaldan paylaş</small><a href={latestInvitationUrl}>{latestInvitationUrl}</a><button type="button" className="text-button" onClick={()=>navigator.clipboard?.writeText(latestInvitationUrl)}>Bağlantıyı kopyala</button></div>}
      {royaltyInvitations.length===0?<p className="helper">Henüz iş birlikçi daveti oluşturulmadı.</p>:royaltyInvitations.map(item=><div className="invitation-row" key={item.id}><div><strong>{item.beneficiary_name} · %{item.share_percent}</strong><small>{item.invited_email} · {item.role} · {new Date(item.expires_at).toLocaleDateString("tr-TR")} tarihine kadar</small></div><span className={item.status==="accepted"?"invitation-accepted":item.status==="pending"?"invitation-pending":"invitation-closed"}>{({pending:"Bekliyor",accepted:"Kabul edildi",rejected:"Reddedildi",expired:"Süresi doldu",revoked:"İptal edildi"})[item.status]||item.status}</span>{item.status==="pending"&&<button type="button" className="danger-text-button" disabled={busy} onClick={()=>cancelRoyaltyInvitation(item.id)}>İptal</button>}</div>)}
      <p className="helper">Davetler 7 gün geçerlidir. Kabul için davet edilen e-posta ile eşleşen doğrulanmış hesap gerekir. Bu kayıt tek başına hukuki hak sahipliği veya ödeme doğrulaması değildir.</p>
     </section>
     <section className="credits-box royalty-dispute-box">
      <div className="metadata-title"><div><h3>Telif payı uyuşmazlık merkezi</h3><p>Pay kaydıyla ilgili itirazları, yanıtları ve sonuç notlarını tarihçeli olarak takip et.</p></div><span className="credits-count">{royaltyDisputes.filter(x=>["open","responded"].includes(x.status)).length} açık</span></div>
      <form className="contributor-add dispute-create-form" onSubmit={openRoyaltyDispute}>
       <select aria-label="İtiraz edilen telif payı" value={newDispute.split_id} onChange={e=>setNewDispute({...newDispute,split_id:e.target.value})}><option value="">Genel uyuşmazlık (belirli pay yok)</option>{royaltySplits.map(item=><option key={item.id} value={item.id}>{item.beneficiary_name} · %{item.share_percent} · {item.role}</option>)}</select>
       <input aria-label="Uyuşmazlık konusu" placeholder="Uyuşmazlık konusu" minLength="4" maxLength="160" value={newDispute.subject} onChange={e=>setNewDispute({...newDispute,subject:e.target.value})} required/>
       <textarea aria-label="Uyuşmazlık açıklaması" placeholder="İtirazın ayrıntıları ve talep edilen inceleme" minLength="10" maxLength="5000" rows="3" value={newDispute.description} onChange={e=>setNewDispute({...newDispute,description:e.target.value})} required/>
       <button className="secondary-button" disabled={busy||!selectedSong}>Uyuşmazlık kaydı aç</button>
      </form>
      {royaltyDisputes.length===0?<p className="helper">Henüz uyuşmazlık kaydı yok.</p>:royaltyDisputes.map(item=><div className="dispute-row" key={item.id}><div><strong>#{item.id} · {item.subject}</strong><small>{new Date(item.created_at).toLocaleString("tr-TR")}</small></div><span className={"dispute-status dispute-"+item.status}>{({open:"Açık",responded:"Yanıtlandı",resolved:"Sonuçlandı",withdrawn:"Geri çekildi"})[item.status]||item.status}</span><button type="button" className="text-button" onClick={()=>inspectRoyaltyDispute(item.id)}>Geçmişi görüntüle</button></div>)}
      {selectedDispute&&<div className="dispute-detail"><div className="metadata-title"><div><h4>#{selectedDispute.id} · {selectedDispute.subject}</h4><p>{selectedDispute.description}</p></div><button type="button" className="text-button" onClick={()=>setSelectedDispute(null)}>Kapat</button></div>
       <div className="dispute-events">{(selectedDispute.events||[]).map(event=><article key={event.id}><strong>{({opened:"Kayıt açıldı",response:"Yanıt",resolved:"Sonuç",withdrawn:"Geri çekildi"})[event.event_type]||event.event_type}</strong><small>{new Date(event.created_at).toLocaleString("tr-TR")} · Kullanıcı #{event.actor_id}</small><p>{event.message}</p></article>)}</div>
       {selectedDispute.status!=="resolved"&&selectedDispute.status!=="withdrawn"&&<div className="dispute-actions">
        {selectedDispute.opened_by!==user.id&&<><textarea rows="2" placeholder="Uyuşmazlığa yanıtınız" value={disputeMessage} onChange={e=>setDisputeMessage(e.target.value)}/><button type="button" className="secondary-button" disabled={busy||disputeMessage.trim().length<2} onClick={submitDisputeResponse}>Yanıt gönder</button></>}
        {selectedDispute.opened_by===user.id&&<button type="button" className="danger-text-button" disabled={busy} onClick={withdrawDispute}>Uyuşmazlığı geri çek</button>}
        {selectedDispute.opened_by!==user.id&&<><textarea rows="2" placeholder="Katalog sahibi sonuç notu" value={disputeResolution} onChange={e=>setDisputeResolution(e.target.value)}/><button type="button" className="primary-button" disabled={busy||disputeResolution.trim().length<10} onClick={submitDisputeResolution}>Sonuçlandır</button></>}
       </div>}
      </div>}
      <p className="helper">Bu merkez dahili kayıt ve iletişim aracıdır; arabuluculuk, tahkim, hukuki karar, hak sahipliği doğrulaması veya otomatik telif payı değişikliği değildir.</p>
     </section>
     <section className="rights-history royalty-agreement-history">
      <div className="metadata-title"><div><h3>Telif anlaşması sürüm geçmişi</h3><p>Pay ve bekleyen davet değişikliklerinin anlık görüntüleri saklanır.</p></div><span className="credits-count">{royaltyAgreementVersions.length} sürüm</span></div>
      {royaltyAgreementVersions.length===0?<p className="helper">Henüz bir telif anlaşması sürümü oluşturulmadı. İlk pay veya davet kaydıyla otomatik oluşur.</p>:royaltyAgreementVersions.map(item=><article className="agreement-version-row" key={item.id}><div><strong>v{item.version_number} · {({split_created:"Pay eklendi",split_deleted:"Pay silindi",invitation_created:"Davet oluşturuldu",invitation_revoked:"Davet iptal edildi",invitation_accepted:"Davet kabul edildi",invitation_rejected:"Davet reddedildi"})[item.change_type]||item.change_type}</strong><small>{new Date(item.created_at).toLocaleString("tr-TR")} · Kullanıcı #{item.changed_by}</small></div><span>%{(item.snapshot.allocated_share_bps/100).toFixed(2)} ayrılmış · %{(item.snapshot.reserved_share_bps/100).toFixed(2)} bekleyen</span></article>)}
      <p className="helper">Her sürüm, o andaki kabul edilmiş payları ve bekleyen davet rezervasyonlarını JSON anlık görüntüsü olarak saklar. Geçmiş hesaplamalar geriye dönük değiştirilmez.</p>
     </section>
     <section className="rights-history">
      <div className="metadata-title"><div><h3>Telif beyanı geçmişi</h3><p>Her onay yeni bir kayıt olarak saklanır; önceki beyanlar değiştirilmez.</p></div></div>
      {rightsHistory.length===0?<p className="helper">Henüz geçmiş beyan kaydı bulunmuyor.</p>:rightsHistory.slice(0,5).map(item=><div className="rights-history-row" key={item.id}><strong>{item.contract_version}</strong><span>{new Date(item.accepted_at).toLocaleString("tr-TR")}</span><small>Kullanıcı #{item.accepted_by} · Hak, dağıtım, sample ve beat beyanları onaylandı</small></div>)}
     </section>
     {validation&&<div className="validation-result"><strong>{validation.valid?"Ön doğrulama başarılı":"Eksik metadata alanları var"}</strong><span>{validation.valid?"Temel alanlar tamamlandı. Partner kontrolü ayrıca gereklidir.":validation.missing_fields.join(" · ")}</span></div>}
    </div>
    <div className="upload-grid">
     <div className="upload-tile"><div className="tile-icon"><AudioLines/></div><h3>Master ses dosyası</h3><p>WAV, FLAC, MP3 veya M4A · En fazla 500 MB</p><label className="file-picker">Dosya seç<input type="file" accept=".wav,.flac,.mp3,.m4a,audio/*" onChange={e=>setAudio(e.target.files?.[0]||null)}/></label>{audio&&<div className="file-picked">{audio.name}<button onClick={()=>setAudio(null)} type="button">×</button></div>}{audio&&<button className="secondary-button" disabled={busy} onClick={()=>sendFile("audio",audio)}>Ses dosyasını yükle</button>}{audioProgress>0&&audioProgress<100&&<div className="progress"><i style={{width:audioProgress+"%"}}/></div>}{assetByKind.audio&&<small className="asset-info">Yüklendi · {assetByKind.audio.duration_seconds??"—"} sn · {assetByKind.audio.sample_rate??"—"} Hz</small>}</div>
     <div className="upload-tile"><div className="tile-icon"><ImageIcon/></div><h3>Kapak görseli</h3><p>JPG veya PNG · Kare · En az 1400 × 1400 px · 15 MB</p><label className="file-picker">Görsel seç<input type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" onChange={e=>setCover(e.target.files?.[0]||null)}/></label>{cover&&<div className="file-picked">{cover.name}<button onClick={()=>setCover(null)} type="button">×</button></div>}{cover&&<button className="secondary-button" disabled={busy} onClick={()=>sendFile("cover",cover)}>Kapağı yükle</button>}{coverProgress>0&&coverProgress<100&&<div className="progress"><i style={{width:coverProgress+"%"}}/></div>}{assetByKind.cover&&<small className="asset-info">Doğrulandı · {assetByKind.cover.width} × {assetByKind.cover.height} · JPEG</small>}</div>
    </div>
   </>}
  </section>

  <section className="panel integration-panel">
   <div className="panel-heading"><div><span className="step">API</span><h2>Dağıtım ortağı bağlantı merkezi</h2></div><ShieldCheck/></div>
   <p className="muted distribution-note">Yetkili dağıtım ortağına geçiş için teknik hazırlık ve bağlantı durumunu takip et. Gizli anahtarlar bu ekranda gösterilmez.</p>
   {!integrationStatus?<p className="helper">Bağlantı durumu yükleniyor…</p>:<>
    <div className="integration-status-row"><span className="status-dot pending"></span><strong>{integrationStatus.state==="awaiting_partner"?"Henüz dağıtım ortağı seçilmedi":integrationStatus.state==="configuration_incomplete"?"Partner yapılandırması eksik":"Kimlik bilgileri var · Adaptör bekleniyor"}</strong><small>{integrationStatus.sandbox?"Sandbox ayarı açık":"Canlı ortam seçeneği işaretli"}</small></div>
    <div className="integration-checks">{Object.entries(integrationStatus.configured_fields||{}).map(([key,ready])=><div key={key}><span>{key==="provider_code"?"Partner kodu":key==="api_base_url"?"API adresi":key==="api_token"?"API kimlik bilgisi":"Webhook imza anahtarı"}</span><b className={ready?"check-ready":"check-pending"}>{ready?"Yapılandırıldı":"Bekleniyor"}</b></div>)}</div>
    <ul className="integration-next-steps">{(integrationStatus.next_steps||[]).map((step,index)=><li key={index}>{step}</li>)}</ul>
    <p className="distribution-disclaimer">Canlı teslimat: devre dışı · Partner adaptörü: mevcut değil · Webhook işleme: devre dışı. Bu panel gerçek platform bağlantısı veya teslimat onayı anlamına gelmez.</p>
   </>}
  </section>

  <section className="panel distribution-panel">
   <div className="panel-heading"><div><span className="step">04</span><h2>Dağıtım merkezi</h2></div><Radio/></div>
   <p className="muted distribution-note">Hazır olan şarkını hedef platformlar için NOKTASIZ incelemesine gönderebilirsin. Bu işlem platformlara otomatik teslimat yapmaz.</p>
   {ddexSchemaStatus&&<div className={ddexSchemaStatus.schema_file_available?"ddex-schema-status schema-ready":"ddex-schema-status schema-missing"}><strong>ERN {ddexSchemaStatus.schema_version} XSD: {ddexSchemaStatus.schema_file_available?"Yüklü ve yerel doğrulamaya hazır":"Şema dosyası bekleniyor"}</strong><small>{ddexSchemaStatus.schema_file_available?"Kuyruk işçisi XML yapısını yerel şemaya göre denetler. Yayın profili ve DSP kabulü ayrıca değerlendirilir.":"Resmî DDEX ERN 4.3.2 XSD paketini ve AVS XSD dosyasını lisans koşullarına uygun şekilde ddex-schemas/ern432 dizinine yerleştirip DDEX_ERN_XSD_PATH ayarını yapılandırın."}</small></div>}
   <div className="readiness-actions"><button className="secondary-button" type="button" disabled={busy||!selected} onClick={checkReleaseReadiness}>Yayın uygunluğunu kontrol et</button>{releaseReadiness&&String(releaseReadiness.song_id)===String(selectedSong)&&<span className={releaseReadiness.ready?"readiness-ok":"readiness-pending"}>{releaseReadiness.ready?"Kontrol başarılı":"Eksikler var"}</span>}</div>{releaseReadiness&&String(releaseReadiness.song_id)===String(selectedSong)&&<div className="readiness-result"><strong>{releaseReadiness.ready?"İç incelemeye hazır":"Düzeltilmesi gerekenler"}</strong>{releaseReadiness.missing_fields?.length>0&&<p>Eksik alanlar: {releaseReadiness.missing_fields.join(", ")}</p>}{releaseReadiness.errors?.map((item,index)=><p key={"e"+index}>{item}</p>)}{releaseReadiness.warnings?.map((item,index)=><p key={"w"+index}>Uyarı: {item}</p>)}</div>}<div className="platform-grid">{platforms.map(platform=><label className="platform-choice" key={platform.code}><input type="checkbox" checked={selectedPlatforms.includes(platform.code)} onChange={e=>setSelectedPlatforms(prev=>e.target.checked?[...prev,platform.code]:prev.filter(code=>code!==platform.code))}/><span>{platform.name}</span></label>)}</div>
   <button className="primary-button" disabled={busy||!selected||selectedPlatforms.length===0} onClick={submitDistribution}>İç inceleme talebi oluştur</button>
   <div className="request-list"><strong>Dağıtım taleplerim</strong>{distributionRequests.length===0?<p className="helper">Henüz dağıtım talebin yok.</p>:distributionRequests.map(request=><article className="request-row" key={request.id}><div><b>Talep #{request.id}</b><small>{request.items.map(item=>item.platform_name).join(" · ")}</small><span>{request.status==="pending_review"?"NOKTASIZ iç incelemesinde":request.status==="cancelled"?"İptal edildi":request.status}</span></div><div className="request-actions">{request.status==="pending_review"&&<button className="text-button" type="button" disabled={busy} onClick={()=>cancelDistribution(request.id)}>İptal et</button>}<button className="text-button" type="button" disabled={busy} onClick={()=>downloadDeliveryPackage(request.id)}>Manifest indir</button><button className="text-button" type="button" disabled={busy} onClick={()=>downloadDDEXDraft(request.id)}>DDEX XML taslağı</button><button className="text-button" type="button" disabled={busy} onClick={()=>showDistributionJobs(request.id)}>Kuyruk durumu</button></div>{queueJobs[request.id]&&<div className="queue-job-list">{queueJobs[request.id].map(job=><div className="queue-job-entry" key={job.id}><small>Platform kalemi #{job.item_id} · {({queued_for_preflight:"Ön kontrol kuyruğunda",processing:"Kontrol ediliyor",blocked_metadata:"Metadata eksik",blocked_schema_missing:"XSD dosyası eksik",xsd_validation_failed:"XSD doğrulaması başarısız",xsd_valid_pending_profile_review:"XSD doğrulandı · Profil incelemesi bekliyor",worker_error:"İşçi hatası"}[job.status]||job.status)} · Deneme {job.attempt_count}/{job.max_attempts}</small>{job.last_error&&<small className="queue-error">{job.last_error}</small>}{["blocked_metadata","blocked_schema_missing","xsd_validation_failed","worker_error"].includes(job.status)&&<button className="text-button" type="button" disabled={busy} onClick={()=>retryPreflightJob(request.id,job.id)}>Tekrar ön kontrole al</button>}</div>)}</div>}</article>)}</div>
   <p className="distribution-disclaimer">DDEX XML dosyası kurum içi taslaktır. Yerel XSD doğrulaması etkin olsa bile ERN yayın profili, lisans, hak kontrolü ve DSP kabulü ayrıca gereklidir. Gerçek platform teslimatı devre dışıdır.</p>
  </section>


  <section className="panel profile-panel">
   <div className="panel-heading"><div><span className="step">06</span><h2>Sanatçı platform profilleri</h2></div><Music2/></div>
   <p className="muted distribution-note">Resmi sanatçı profil bağlantılarını tek yerde sakla. Doğrulama işlemleri ilgili platformun kendi resmi sürecinde tamamlanır.</p>
   <form className="profile-form" onSubmit={addArtistProfile}>
    <label>Platform<select value={profilePlatform} onChange={e=>setProfilePlatform(e.target.value)}>{platforms.map(p=><option key={p.code} value={p.code}>{p.name}</option>)}</select></label>
    <label>Sanatçı profil bağlantısı<input type="url" required value={profileUrl} onChange={e=>setProfileUrl(e.target.value)} placeholder="https://…"/></label>
    <button className="primary-button" disabled={busy||!selectedArtist||!profileUrl}>Profil bağlantısını kaydet</button>
   </form>
   <div className="profile-list">{artistProfiles.filter(p=>String(p.artist_id)===String(selectedArtist)).length===0?<p className="helper">Bu sanatçı için henüz platform profili eklenmedi.</p>:artistProfiles.filter(p=>String(p.artist_id)===String(selectedArtist)).map(profile=><article className="profile-row" key={profile.id}><div><strong>{profile.platform_name}</strong>{editingProfileId===profile.id?<input type="url" value={editingProfileUrl} onChange={e=>setEditingProfileUrl(e.target.value)} aria-label={profile.platform_name+" profil bağlantısı"}/>:<a href={profile.profile_url} target="_blank" rel="noreferrer">{profile.profile_url}</a>}<small>Durum: {profile.verification_status}</small></div><div className="profile-actions">{editingProfileId===profile.id?<><button className="text-button" type="button" disabled={busy||!editingProfileUrl} onClick={()=>savePlatformProfile(profile.id)}>Kaydet</button><button className="text-button" type="button" onClick={()=>setEditingProfileId(null)}>Vazgeç</button></>:<><button className="text-button" type="button" disabled={busy} onClick={()=>{setEditingProfileId(profile.id);setEditingProfileUrl(profile.profile_url);}}>Düzenle</button><button className="text-button danger-text" type="button" disabled={busy} onClick={()=>removePlatformProfile(profile.id)}>Sil</button>{profile.verification_status!=="manual_pending"&&<button className="text-button" type="button" disabled={busy} onClick={()=>verifyArtistProfile(profile.id)}>Doğrulamayı takip et</button>}</>}</div></article>)}</div>
   <p className="distribution-disclaimer">Bu ekran profil bağlantılarını ve manuel doğrulama takibini yönetir; Spotify for Artists, Apple Music for Artists veya diğer platformlara otomatik doğrulama başvurusu göndermez.</p>
  </section>

  <section className="panel seo-panel">
   <div className="panel-heading"><div><span className="step">07</span><h2>AI & SEO stüdyosu</h2></div><Activity/></div>
   <p className="muted distribution-note">Şarkı bilgilerine göre YouTube, Spotify pitch, Instagram, TikTok ve basın içerikleri oluştur. Bu sürüm gerçek AI servisi değil, düzenlenebilir yerel şablon üreticisidir.</p>
   <div className="seo-controls"><label>Dil<select value={seoLanguage} onChange={e=>setSeoLanguage(e.target.value)}><option value="tr">Türkçe</option><option value="en">English</option></select></label><button className="primary-button" disabled={busy||!selected} onClick={generateSeo}>İçerik paketi oluştur</button></div>
   {seoPlan&&<div className="seo-results"><div className="seo-summary"><strong>{seoPlan.youtube_title}</strong><small>Üretim modu: {seoPlan.generation_mode} · Anahtar kelimeler: {seoPlan.keywords.join(", ")}</small><small>Hashtag: {seoPlan.hashtags.join(" ")}</small></div>
    {seoPlan.contents.map(item=><article className="seo-content" key={item.id}><div><strong>{item.channel.toUpperCase()} · {item.content_type}</strong><div className="seo-actions"><button type="button" className="text-button" onClick={()=>copyText(item.body)}>Kopyala</button><button type="button" className="text-button" disabled={busy} onClick={()=>saveSeoContent(item.id,item.body)}>Kaydet</button></div></div><textarea rows="4" value={item.body} onChange={e=>setSeoPlan(prev=>({...prev,contents:prev.contents.map(c=>c.id===item.id?{...c,body:e.target.value}:c)}))}/></article>)}
   </div>}
  </section>

  <section className="panel smart-link-panel">
   <div className="panel-heading"><div><span className="step">08</span><h2>Smart Link & QR</h2></div><LinkIcon/></div>
   <p className="muted distribution-note">Seçili şarkı için tek paylaşım bağlantısı oluştur. En az bir geçerli platform bağlantısı ekle.</p>
   <div className="smart-destinations">{[["spotify","Spotify"],["apple_music","Apple Music"],["youtube_music","YouTube Music"],["tiktok","TikTok"],["meta","Instagram / Facebook"]].map(([code,label])=><label key={code}>{label}<input type="url" placeholder="https://" value={smartDestinations[code]} onChange={e=>setSmartDestinations({...smartDestinations,[code]:e.target.value})}/></label>)}</div>
   <button className="primary-button" disabled={busy||!selected} onClick={makeSmartLink}>Smart Link oluştur</button>
   <div className="smart-link-list">{smartLinks.filter(link=>String(link.song_id)===String(selectedSong)).map(link=><article className="smart-link-row" key={link.id}><div><strong>{link.public_url}</strong><small>{link.click_count} tıklama · {link.destinations.length} platform</small><button type="button" className="text-button" onClick={()=>copyText(link.public_url)}>Bağlantıyı kopyala</button></div><img src={(import.meta.env.VITE_API_BASE_URL||"http://localhost:8000/api/v1")+"/smart-links/public/"+link.slug+"/qr"} alt="Smart Link QR kodu"/></article>)}</div>
   <p className="distribution-disclaimer">Tıklama sayısı yönlendirme endpoint'inde kaydedilir. Pre-Save, platforma özel izinli entegrasyon olmadan etkinleştirilmez.</p>
  </section>
  <section className="panel analytics-panel">
   <div className="panel-heading"><div><span className="step">05</span><h2>Dinlenme ve gelir raporları</h2></div><Activity/></div>
   <p className="muted distribution-note">Dağıtım ortağından aldığın CSV veya XLSX raporunu içe aktar. Şarkılar ISRC koduyla eşleştirilir.</p>
   <div className="report-upload">
    <label>Platform<select value={reportPlatform} onChange={e=>setReportPlatform(e.target.value)}>{platforms.map(p=><option key={p.code} value={p.code}>{p.name}</option>)}</select></label>
    <label className="file-picker">Rapor dosyası seç<input type="file" accept=".csv,.xlsx" onChange={e=>setReportFile(e.target.files?.[0]||null)}/></label>
    {reportFile&&<span className="report-filename">{reportFile.name} · {(reportFile.size/1024/1024).toFixed(2)} MB</span>}
    <small className="helper">CSV veya XLSX · En fazla 25 MB · ISRC kodları sanatçı kataloğunuzdaki kayıtlarla eşleştirilir.</small>
    <button className="primary-button" disabled={busy||!reportFile} onClick={importReport}>Raporu içe aktar</button>
   </div>
   {importJob&&<div className="import-result"><strong>İçe aktarma #{importJob.id} · {importJob.status}</strong><span>{importJob.rows_imported}/{importJob.rows_total} satır aktarıldı</span>{importJob.errors?.length>0&&<div className="import-errors"><small>{importJob.errors.length} satırda hata bulundu (ilk 100 hata gösterilir).</small>{importJob.errors.map((item,index)=><p key={index}>Satır {item.row}: {item.message}</p>)}</div>}</div>}
   <div className="analytics-summary">
    <div><strong>Platform bazlı dinlenmeler</strong>{analyticsOverview?.streams_by_platform?.length?analyticsOverview.streams_by_platform.map(row=><p key={row.platform}><span>{row.platform}</span><b>{Number(row.streams).toLocaleString("tr-TR")}</b></p>):<small>Henüz içe aktarılmış dinlenme raporu yok.</small>}</div>
    <div><strong>Raporlanan brüt gelir</strong>{analyticsOverview?.gross_revenue_by_platform_currency?.length?analyticsOverview.gross_revenue_by_platform_currency.map((row,i)=><p key={row.platform+row.currency+i}><span>{row.platform} · {row.currency}</span><b>{row.gross_revenue}</b></p>):<small>Henüz içe aktarılmış gelir raporu yok.</small>}</div>
   </div>
   <p className="distribution-disclaimer">{analyticsOverview?.revenue_note||"Gelir tutarları kaynak raporun para biriminde gösterilir; tahmini dinlenme başı gelir hesaplanmaz."}</p>
   <div className="royalty-ledger">
    <div className="ledger-heading"><strong>Komisyon ve sanatçı payı</strong><span>Geliştirme varsayılanı: %15</span></div>
    {revenueReports.length===0?<small>Hesaplama için önce bir gelir raporu içe aktar.</small>:revenueReports.map(report=><div className="royalty-report" key={report.id}><div><b>{report.platform_name} · Rapor #{report.id}</b><small>{report.period_start} – {report.period_end}</small><small>{report.royalty_status==="estimate"?"Hesaplandı":"Henüz hesaplanmadı"}</small></div>{report.royalty_calculation_id?<span className="ledger-done">Hesaplandı</span>:<button className="text-button" type="button" disabled={busy} onClick={()=>calculateRoyalties(report.id)}>Payı hesapla</button>}</div>)}
    {royaltyCalculations.map(calc=><article className="royalty-calculation" key={calc.id}><strong>{calc.platform_name} · %{(calc.commission_rate_bps/100).toFixed(2)} komisyon</strong>{calc.totals_by_currency.map(total=><div key={total.currency}><span>{total.currency} · Brüt {total.gross_revenue}</span><span>Komisyon {total.commission_amount}</span><b>Sanatçı payı {total.artist_share_amount}</b></div>)}<button type="button" className="text-button" disabled={busy} onClick={()=>exportRoyaltyStatement(calc.id)}>CSV hakediş dökümünü indir</button></article>)}
   </div>
   <p className="distribution-disclaimer">Komisyon oranı ROYALTY_COMMISSION_RATE_BPS ayarıyla yapılandırılır; %15 yalnızca geliştirme varsayılanıdır ve sözleşme oranı olarak kabul edilmemelidir. Sanatçı payı tahminidir; vergi, stopaj, ödeme masrafı, iade/itiraz ve diğer kesintiler dahil değildir. Banka ödemesi yapılmaz.</p>
   <div className="import-history"><strong>Son rapor aktarımları</strong>{importJobs.length===0?<small>Henüz rapor aktarımı yok.</small>:importJobs.slice(0,5).map(job=><div key={job.id}><span>#{job.id} · {job.file_name}</span><b>{job.rows_imported}/{job.rows_total} · {job.status}</b></div>)}</div>
  </section>
  <div className="trust-note"><ShieldCheck size={17}/><span>Dosyalar özel depolamada saklanır. Yüklenen dosyalar yalnızca yetkili hesabın tarafından erişilebilir. Bu aşama müzik platformlarına dağıtım yapmaz.</span></div>
  <footer>NOKTASIZ STÜDYO · Ücretsiz sanatçı hesabı · v2.7.0</footer>
 </div>;
}


function PublicSmartLink({slug}){
 const [link,setLink]=useState(null),[error,setError]=useState("");
 useEffect(()=>{getPublicSmartLink(slug).then(setLink).catch(e=>setError(explain(e)));},[slug]);
 const apiBase=import.meta.env.VITE_API_BASE_URL||"http://localhost:8000/api/v1";
 return <main className="public-link-shell"><section className="public-link-card"><div className="auth-symbol"><Disc3 size={27}/></div><p className="eyebrow">NOKTASIZ · SMART LINK</p>{error?<h1>{error}</h1>:!link?<h1>Bağlantı açılıyor…</h1>:<><h1>{link.song_title}</h1><p className="muted">{link.artist_name}</p><div className="public-platforms">{link.destinations.map(item=><a key={item.platform_code} href={apiBase+"/smart-links/public/"+slug+"/go/"+item.platform_code}>{item.platform_name}<span>Dinle ↗</span></a>)}</div></>}<small>Bağımsız müzik · NOKTASIZ STÜDYO</small></section></main>;
}


function AdminDeletionConsole({user,onLogout}){
 const [items,setItems]=useState([]),[total,setTotal]=useState(0),[statusFilter,setStatusFilter]=useState("pending_review");
 const [selected,setSelected]=useState(null),[events,setEvents]=useState([]),[note,setNote]=useState("");
 const [busy,setBusy]=useState(false),[error,setError]=useState(""),[notice,setNotice]=useState("");
 async function load(){setBusy(true);setError("");try{const result=await listAdminDeletionRequests({status:statusFilter,limit:100});setItems(result.items);setTotal(result.total);if(selected&&!result.items.some(x=>x.id===selected.id))setSelected(null);}catch(e){setError(explain(e));}finally{setBusy(false);}}
 useEffect(()=>{load();},[statusFilter]);
 useEffect(()=>{if(!selected){setEvents([]);return;}listAdminDeletionRequestEvents(selected.id).then(setEvents).catch(e=>setError(explain(e)));},[selected?.id]);
 async function decide(decision){if(!selected||note.trim().length<10)return;const label=decision==="approve_manual_review"?"manuel inceleme için onaylamak":"reddetmek";if(!window.confirm(`Talebi ${label} istediğine emin misin? Bu karar hesabı silmez.`))return;setBusy(true);setError("");setNotice("");try{const result=await reviewAdminDeletionRequest(selected.id,{decision,note:note.trim()});setNotice(result.message);setNote("");await load();const fresh=await listAdminDeletionRequestEvents(selected.id);setEvents(fresh);setSelected(current=>current?{...current,status:result.status}:null);}catch(e){setError(explain(e));}finally{setBusy(false);}}
 const pending=items.filter(x=>x.status==="pending_review").length;
 return <main className="shell admin-console"><header className="topbar"><a className="brand" href="/"><span className="brand-mark"><Disc3 size={22}/></span><span>NOKTASIZ <b>STÜDYO</b></span></a><div className="user-menu"><span>{user.email} · Yönetici</span><button className="icon-button" onClick={onLogout} title="Çıkış yap"><LogOut size={17}/></button></div></header><section className="admin-hero"><p className="eyebrow">YÖNETİM · HESAP YAŞAM DÖNGÜSÜ</p><h1>Hesap silme talepleri</h1><p className="muted">Talepleri incele, gerekçeli karar kaydet ve değiştirilemeyen denetim geçmişini görüntüle. Bu panel hiçbir hesabı veya mali kaydı silmez.</p></section>
 <section className="panel admin-review-panel"><div className="admin-toolbar"><div><strong>{total} kayıt</strong><small>{statusFilter==="pending_review"?"Bekleyen incelemeler":statusFilter==="reviewed_approved"?"Manuel incelemeye yönlendirilenler":statusFilter==="reviewed_rejected"?"Reddedilenler":"İptal edilenler"}</small></div><select value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}><option value="pending_review">Bekleyenler</option><option value="reviewed_approved">İnceleme onaylandı</option><option value="reviewed_rejected">Reddedildi</option><option value="cancelled">İptal edildi</option></select><button className="secondary-button" disabled={busy} onClick={load}>Yenile</button></div>
 {error&&<p className="error-text">{error}</p>}{notice&&<p className="success-text">{notice}</p>}
 <div className="admin-review-layout"><div className="admin-request-list">{items.length===0?<p className="muted">Bu filtrede talep bulunmuyor.</p>:items.map(item=><button type="button" key={item.id} className={`admin-request-item ${selected?.id===item.id?"selected":""}`} onClick={()=>{setSelected(item);setNote("");}}><span><strong>#{item.id} · {item.email}</strong><small>{new Date(item.created_at).toLocaleString("tr-TR")}</small><small>{item.reason||"Talep nedeni belirtilmemiş"}</small></span><b className={item.status==="pending_review"?"pending":"reviewed"}>{item.status}</b></button>)}</div>
 <div className="admin-request-detail">{!selected?<p className="muted">Detay ve denetim geçmişi için bir talep seç.</p>:<><div className="admin-detail-heading"><div><small>TALEP #{selected.id}</small><h2>{selected.email}</h2></div><span>{selected.status}</span></div><p className="muted">{selected.reason||"Talep nedeni belirtilmemiş."}</p><p className="helper">Kullanıcı ID: {selected.user_id} · Oluşturulma: {new Date(selected.created_at).toLocaleString("tr-TR")}</p>{selected.status==="pending_review"&&<div className="admin-decision"><label>İnceleme notu (en az 10 karakter)<textarea rows="4" value={note} onChange={e=>setNote(e.target.value)} placeholder="Kimlik, sözleşme, telif, itiraz ve saklama yükümlülükleriyle ilgili inceleme notu…"/></label><div><button className="primary-button" disabled={busy||note.trim().length<10} onClick={()=>decide("approve_manual_review")}>Manuel incelemeye yönlendir</button><button className="danger-button" disabled={busy||note.trim().length<10} onClick={()=>decide("reject")}>Talebi reddet</button></div><small className="helper">Onay kararı fiziksel hesap silme izni veya işlemi değildir. Veri silme/pseudonimleştirme ayrı hukuki ve operasyonel onay gerektirir.</small></div>}
 <div className="admin-audit"><h3>Denetim geçmişi</h3>{events.length===0?<small>Henüz olay kaydı yok.</small>:events.map(event=><article key={event.id}><strong>{event.event_type}</strong><small>{new Date(event.created_at).toLocaleString("tr-TR")} · Kullanıcı #{event.actor_user_id}</small><p>{event.note||"Not eklenmedi."}</p><small>{event.previous_status||"—"} → {event.new_status}</small></article>)}</div></>}</div></div></section><p className="distribution-disclaimer">Yetkili yönetici erişimi gerekir. Bu sürüm manuel silme çalıştırmaz; kullanıcı hesabı, katalog, telif, royalty, finans ve denetim kayıtları korunur.</p><footer>NOKTASIZ STÜDYO · YÖNETİM PANELİ · 2.7</footer></main>;
}

function AuthenticatedApp(){
 const [user,setUser]=useState(null),[checking,setChecking]=useState(true);
 useEffect(()=>{refreshSession().then(result=>setUser(result.user)).catch(()=>setAccessToken(null)).finally(()=>setChecking(false));},[]);
 async function signOut(){await logout();setUser(null);}
 if(checking)return <main className="shell"><div className="loading-state"><Disc3 className="spin"/><p>Stüdyo hazırlanıyor…</p></div></main>;
 if(user&&window.location.pathname==="/admin/deletion-requests")return user.role==="admin"?<AdminDeletionConsole user={user} onLogout={signOut}/>:<main className="shell"><section className="auth-card"><h1>Yetki gerekli</h1><p className="muted">Bu yönetim alanına erişim yetkin bulunmuyor.</p><button className="secondary-button" onClick={()=>{window.location.href="/";}}>Stüdyoya dön</button></section></main>;
 if(user&&window.location.pathname==="/admin/operations")return user.role==="admin"?<AdminOperations user={user} onLogout={signOut}/>:<main className="shell"><section className="auth-card"><h1>Yetki gerekli</h1><p className="muted">Bu yönetim alanına erişim yetkin bulunmuyor.</p><button className="secondary-button" onClick={()=>{window.location.href="/";}}>Stüdyoya dön</button></section></main>;
 return <main className="shell">{user?<Studio user={user} onLogout={signOut}/>:<><header className="topbar"><a className="brand" href="/"><span className="brand-mark"><Disc3 size={22}/></span><span>NOKTASIZ <b>STÜDYO</b></span></a><span className="environment">ARTIST WORKSPACE</span></header><AuthScreen onAuthenticated={setUser}/><div className="auth-foot"><Activity size={15}/> Güvenli oturum · Ücretsiz sanatçı hesabı · Bağımsız müzik için</div></>}</main>;
}

export default function App(){
 const pathname=typeof window!=="undefined"?window.location.pathname:"/";
 const publicMatch=pathname.match(/^\/s\/([a-z0-9-]+)$/);
 if(publicMatch)return <PublicSmartLink slug={publicMatch[1]}/>;
 if(pathname==="/account/verify-email")return <AccountActionScreen mode="verify" token={new URLSearchParams(window.location.search).get("token")||""}/>;
 if(pathname==="/account/reset-password")return <AccountActionScreen mode="reset" token={new URLSearchParams(window.location.search).get("token")||""}/>;
  if(pathname==="/account/confirm-email-change")return <AccountActionScreen mode="email-change" token={new URLSearchParams(window.location.search).get("token")||""}/>;
 return <AuthenticatedApp/>;
}
