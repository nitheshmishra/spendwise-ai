import type { Transaction } from './api';
export const incomeCats=['Salary','Freelance','Other income'];
export const expenseCats=['Housing','Food','Transport','Shopping','Bills','Health','Entertainment','Education','Other'];
export const money=(v:number)=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2}).format(v);
export const today=()=>{const d=new Date();return [d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')};
export function totals(tx:Transaction[]){let income=0,expense=0;for(const t of tx){if(t.kind==='income')income+=Math.round(t.amount*100);else expense+=Math.round(t.amount*100)}return {income:income/100,expense:expense/100,balance:(income-expense)/100}}
export function spending(tx:Transaction[]){return expenseCats.map(name=>({name,value:totals(tx.filter(x=>x.category===name)).expense})).filter(x=>x.value>0).sort((a,b)=>b.value-a.value)}
export const percent=(v:number,max:number)=>max>0?Math.round(v/max*100):0;
