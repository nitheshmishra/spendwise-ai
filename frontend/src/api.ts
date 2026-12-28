export type Kind='income'|'expense';
export type Transaction={id:number;kind:Kind;category:string;amount:number;date:string;note:string};
export type Budget={id:number;month:string;category:string;amount:number};
export type Goal={id:number;name:string;target:number;saved:number;deadline:string|null};
export type Account={token:string;user:{name:string;email:string}};
export type Insight={source:'local'|'gemini';text:string;warning?:string};
const base=(import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/$/,'');
export async function api<T>(path:string,token?:string,method='GET',body?:unknown):Promise<T>{
 const response=await fetch(base+'/api'+path,{method,headers:{...(token?{Authorization:'Bearer '+token}:{}),...(body!==undefined?{'Content-Type':'application/json'}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
 if(!response.ok){
  if(response.status===401 && token) window.dispatchEvent(new Event('spendwise:expired'));
  const data=await response.json().catch(()=>({}));
  const detail=data.detail;
  throw new Error(typeof detail==='string'?detail:Array.isArray(detail)?detail.map((d:{msg:string})=>d.msg).join('; '):'Request failed ('+response.status+')');
 }
 return response.json() as Promise<T>;
}
export async function exportCSV(token:string){
 const response=await fetch(base+'/api/csv/export',{headers:{Authorization:'Bearer '+token}});
 if(!response.ok) throw new Error('Export failed. Sign in again if your session expired.');
 const url=URL.createObjectURL(await response.blob()); const link=document.createElement('a');link.href=url;link.download='spendwise-transactions.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
