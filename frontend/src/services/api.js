import axios from "axios";
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? "http://localhost:8000/api/v1" : "/api/v1"),
  timeout: 30000,
  withCredentials: true,
});
let accessToken = null;
let refreshPromise = null;
export function setAccessToken(token) { accessToken = token || null; }
api.interceptors.request.use((config) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});
export async function getSystemHealth(){const {data}=await api.get("/health");return data;}
export async function getSystemVersion(){const {data}=await api.get("/system/version");return data;}
export async function getSystemStatus(){const {data}=await api.get("/system/status");return data;}
export async function refreshSession(){const {data}=await api.post("/auth/refresh");setAccessToken(data.access_token);return data;}
export async function login(credentials){const {data}=await api.post("/auth/login",credentials);setAccessToken(data.access_token);return data;}
export async function registerAccount(details){const {data}=await api.post("/auth/register",details);return data;}
export async function verifyEmail(payload){const {data}=await api.post("/auth/verify-email",payload);return data;}
export async function resendVerification(payload){const {data}=await api.post("/auth/resend-verification",payload);return data;}
export async function requestPasswordReset(payload){const {data}=await api.post("/auth/password-reset/request",payload);return data;}
export async function confirmPasswordReset(payload){const {data}=await api.post("/auth/password-reset/confirm",payload);return data;}
export async function logout(){try{await api.post("/auth/logout");}finally{setAccessToken(null);}}
export async function listArtists(){const {data}=await api.get("/artists");return data;}
export async function createArtist(payload){const {data}=await api.post("/artists",payload);return data;}
export async function updateArtist(artistId,payload){const {data}=await api.patch(`/artists/${artistId}`,payload);return data;}
export async function deleteArtist(artistId){await api.delete(`/artists/${artistId}`);}
export async function listSongs(){const {data}=await api.get("/songs");return data;}
export async function createSong(payload){const {data}=await api.post("/songs",payload);return data;}
export async function updateSong(songId,payload){const {data}=await api.patch(`/songs/${songId}`,payload);return data;}
export async function acceptSongRights(songId,payload){const {data}=await api.post(`/songs/${songId}/rights`,payload);return data;}
export async function getSongRights(songId){const {data}=await api.get(`/songs/${songId}/rights`);return data;}
export async function validateSongMetadata(songId){const {data}=await api.get(`/songs/${songId}/metadata/validate`);return data;}
export async function listPlatforms(){const {data}=await api.get("/distribution/platforms");return data;}
export async function getDistributionIntegrationStatus(){const {data}=await api.get("/distribution/integration-status");return data;}
export async function getReleaseReadiness(songId){const {data}=await api.get(`/distribution/songs/${songId}/readiness`);return data;}
export async function getDistributionPackage(requestId){const {data}=await api.get(`/distribution/requests/${requestId}/package`);return data;}
export async function createDistributionRequest(payload){const {data}=await api.post("/distribution/requests",payload);return data;}
export async function listDistributionRequests(){const {data}=await api.get("/distribution/requests");return data;}
export async function cancelDistributionRequest(requestId){const {data}=await api.post(`/distribution/requests/${requestId}/cancel`);return data;}
export async function listSongAssets(songId){const {data}=await api.get(`/uploads/songs/${songId}/assets`);return data;}
export async function uploadSongAsset(kind,songId,file,onProgress){
 const form=new FormData();form.append("song_id",String(songId));form.append("file",file);
 const {data}=await api.post(`/uploads/${kind}`,form,{timeout:0,onUploadProgress:e=>onProgress?.(e.total?Math.round(e.loaded*100/e.total):0)});
 return data;
}
export default api;

api.interceptors.response.use((response) => response, async (error) => {
  const request = error.config;
  const authRoute = request?.url?.includes("/auth/login") || request?.url?.includes("/auth/register") || request?.url?.includes("/auth/refresh");
  if (error.response?.status !== 401 || !request || request._retry || authRoute) return Promise.reject(error);
  request._retry = true;
  try {
    if (!refreshPromise) {
      refreshPromise = axios.post(`${api.defaults.baseURL}/auth/refresh`, null, { withCredentials: true })
        .then(({data}) => { setAccessToken(data.access_token); return data.access_token; })
        .finally(() => { refreshPromise = null; });
    }
    const token = await refreshPromise;
    request.headers.Authorization = `Bearer ${token}`;
    return api(request);
  } catch (refreshError) {
    setAccessToken(null);
    return Promise.reject(error);
  }
});

export async function uploadAnalyticsReport(platformCode,file){
 const form=new FormData();form.append("platform_code",platformCode);form.append("file",file);
 const {data}=await api.post("/analytics/imports",form,{timeout:0});return data;
}
export async function getAnalyticsOverview(){
 const {data}=await api.get("/analytics/overview");return data;
}
export async function listAnalyticsImports(){
 const {data}=await api.get("/analytics/imports");return data;
}
export async function listRevenueReports(){
 const {data}=await api.get("/analytics/reports");return data;
}
export async function calculateReportRoyalties(reportId){
 const {data}=await api.post(`/analytics/reports/${reportId}/calculate-royalties`);return data;
}
export async function listRoyaltyCalculations(){
 const {data}=await api.get("/analytics/royalties");return data;
}

export async function listArtistProfiles(){const {data}=await api.get("/profiles");return data;}
export async function createArtistProfile(payload){const {data}=await api.post("/profiles",payload);return data;}
export async function updateArtistProfile(profileId,payload){const {data}=await api.patch(`/profiles/${profileId}`,payload);return data;}
export async function deleteArtistProfile(profileId){await api.delete(`/profiles/${profileId}`);}
export async function requestArtistVerification(profileId,payload={}){const {data}=await api.post(`/profiles/${profileId}/verification`,payload);return data;}

export async function generateSeoContent(payload){const {data}=await api.post("/seo/generate",payload);return data;}
export async function listSeoPlans(songId){const {data}=await api.get("/seo/plans",{params:songId?{song_id:songId}:{}});return data;}
export async function updatePromotionalContent(contentId,body){const {data}=await api.patch(`/seo/contents/${contentId}`,{body});return data;}

export async function createSmartLink(payload){const {data}=await api.post("/smart-links",payload);return data;}
export async function listSmartLinks(){const {data}=await api.get("/smart-links");return data;}
export async function getPublicSmartLink(slug){const {data}=await api.get(`/smart-links/public/${slug}`);return data;}

export async function getDDEXErnDraft(requestId){const response=await api.get(`/distribution/requests/${requestId}/ddex-ern`,{responseType:"blob"});return response.data;}

export async function registerSongIsrc(songId,payload){const {data}=await api.post(`/identifiers/songs/${songId}/isrc`,payload);return data;}
export async function registerAlbumUpc(albumId,payload){const {data}=await api.post(`/identifiers/albums/${albumId}/upc`,payload);return data;}
export async function listSongIdentifiers(songId){const {data}=await api.get(`/identifiers/songs/${songId}`);return data;}
export async function listAlbumIdentifiers(albumId){const {data}=await api.get(`/identifiers/albums/${albumId}`);return data;}
export async function listDistributionJobs(requestId){const {data}=await api.get(`/distribution/requests/${requestId}/jobs`);return data;}

export async function getDDEXSchemaStatus(){const {data}=await api.get("/distribution/ddex/schema-status");return data;}
export async function requeueDistributionJob(requestId,jobId){const {data}=await api.post(`/distribution/requests/${requestId}/jobs/${jobId}/requeue`);return data;}

export async function listSongContributors(songId){const {data}=await api.get(`/songs/${songId}/contributors`);return data;}
export async function createSongContributor(songId,payload){const {data}=await api.post(`/songs/${songId}/contributors`,payload);return data;}
export async function updateSongContributor(songId,contributorId,payload){const {data}=await api.patch(`/songs/${songId}/contributors/${contributorId}`,payload);return data;}
export async function deleteSongContributor(songId,contributorId){const {data}=await api.delete(`/songs/${songId}/contributors/${contributorId}`);return data;}
export async function getSongRightsHistory(songId){const {data}=await api.get(`/songs/${songId}/rights/history`);return data;}

export async function listSongRoyaltySplits(songId){const {data}=await api.get(`/songs/${songId}/royalty-splits`);return data;}
export async function createSongRoyaltySplit(songId,payload){const {data}=await api.post(`/songs/${songId}/royalty-splits`,payload);return data;}
export async function deleteSongRoyaltySplit(songId,splitId){const {data}=await api.delete(`/songs/${songId}/royalty-splits/${splitId}`);return data;}


export async function downloadRoyaltyStatement(calculationId){
 const {data}=await api.get(`/analytics/royalties/${calculationId}/statement.csv`,{responseType:"blob"});return data;
}

export async function createRoyaltyInvitation(songId,payload){const {data}=await api.post(`/royalty-invitations/songs/${songId}/royalty-invitations`,payload);return data;}
export async function listRoyaltyInvitations(songId){const {data}=await api.get(`/royalty-invitations/songs/${songId}/royalty-invitations`);return data;}
export async function revokeRoyaltyInvitation(songId,invitationId){const {data}=await api.delete(`/royalty-invitations/songs/${songId}/royalty-invitations/${invitationId}`);return data;}
export async function respondRoyaltyInvitation(payload){const {data}=await api.post("/royalty-invitations/respond",payload);return data;}

export async function listSongRoyaltyDisputes(songId){const {data}=await api.get(`/royalty-disputes/songs/${songId}/disputes`);return data;}
export async function createRoyaltyDispute(songId,payload){const {data}=await api.post(`/royalty-disputes/songs/${songId}/disputes`,payload);return data;}
export async function getRoyaltyDispute(disputeId){const {data}=await api.get(`/royalty-disputes/${disputeId}`);return data;}
export async function respondRoyaltyDispute(disputeId,message){const {data}=await api.post(`/royalty-disputes/${disputeId}/respond`,{message});return data;}
export async function resolveRoyaltyDispute(disputeId,resolution){const {data}=await api.post(`/royalty-disputes/${disputeId}/resolve`,{resolution});return data;}
export async function withdrawRoyaltyDispute(disputeId){const {data}=await api.post(`/royalty-disputes/${disputeId}/withdraw`);return data;}

export async function listSongRoyaltyAgreementVersions(songId){const {data}=await api.get(`/songs/${songId}/royalty-agreements/versions`);return data;}

export async function changePassword(payload){const {data}=await api.post('/auth/password/change',payload);return data;}
export async function exportAccountData(){const {data}=await api.get('/account/export',{responseType:'blob'});return data;}

export async function requestEmailChange(payload){const {data}=await api.post("/auth/email/change/request",payload);return data;}
export async function confirmEmailChange(payload){const {data}=await api.post("/auth/email/change/confirm",payload);return data;}
export async function createAccountDeletionRequest(payload){const {data}=await api.post("/account/deletion-request",payload);return data;}
export async function getAccountDeletionRequest(){const {data}=await api.get("/account/deletion-request");return data.request;}
export async function cancelAccountDeletionRequest(){const {data}=await api.post("/account/deletion-request/cancel");return data;}
export async function uploadArtistImage(artistId,file){const form=new FormData();form.append("file",file);const {data}=await api.post(`/uploads/artists/${artistId}/image`,form,{timeout:0});return data;}
export async function getArtistImage(artistId){const {data}=await api.get(`/uploads/artists/${artistId}/image`,{responseType:"blob"});return data;}
export async function deleteArtistImage(artistId){await api.delete(`/uploads/artists/${artistId}/image`);}

export async function listAdminDeletionRequests(params={}){const {data}=await api.get("/admin/deletion-requests",{params});return data;}
export async function listAdminDeletionRequestEvents(requestId){const {data}=await api.get(`/admin/deletion-requests/${requestId}/events`);return data.events;}
export async function reviewAdminDeletionRequest(requestId,payload){const {data}=await api.post(`/admin/deletion-requests/${requestId}/review`,payload);return data;}

export async function getAdminOperationsOverview(){const {data}=await api.get("/admin/operations/overview");return data;}

export async function getRouteNotePackage(songId){const {data}=await api.get(`/distribution/songs/${songId}/routenote-package`,{responseType:"blob",timeout:0});return data;}
