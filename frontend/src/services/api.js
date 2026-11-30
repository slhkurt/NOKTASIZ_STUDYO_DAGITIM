import axios from "axios";
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 10000,
});
export async function getSystemHealth(){const {data}=await api.get("/health");return data;}
export async function getSystemVersion(){const {data}=await api.get("/system/version");return data;}
export default api;
