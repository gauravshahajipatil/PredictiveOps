const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
export function token(){return localStorage.getItem('po_token')||''}
export async function request<T=any>(path:string, options:RequestInit={}):Promise<T>{
 const headers=new Headers(options.headers); if(!(options.body instanceof FormData)) headers.set('Content-Type','application/json'); if(token()) headers.set('Authorization',`Bearer ${token()}`);
 const res=await fetch(`${API}${path}`,{...options,headers}); if(!res.ok){let msg=`Request failed (${res.status})`;try{const d=await res.json();msg=d.detail||msg}catch{} throw new Error(msg)} return res.status===204?undefined as T:res.json();
}
export async function login(email:string,password:string){const d=await request<any>('/auth/login',{method:'POST',body:JSON.stringify({email,password})});localStorage.setItem('po_token',d.access_token);return d.user}
export async function register(email:string,password:string){const d=await request<any>('/auth/register',{method:'POST',body:JSON.stringify({email,password})});localStorage.setItem('po_token',d.access_token);return d.user}
