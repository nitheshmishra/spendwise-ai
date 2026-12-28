import { describe, expect, it } from 'vitest';
import { totals, spending, percent } from './finance';
import type {Transaction} from './api';
const tx:Transaction[]=[{id:1,kind:'income',category:'Salary',amount:100,date:'2026-01-01',note:''},{id:2,kind:'expense',category:'Food',amount:0.1,date:'2026-01-01',note:''},{id:3,kind:'expense',category:'Food',amount:0.2,date:'2026-01-01',note:''}];
describe('finance math',()=>{it('avoids float accumulation',()=>expect(totals(tx)).toEqual({income:100,expense:0.3,balance:99.7}));it('groups expenses only',()=>expect(spending(tx)).toEqual([{name:'Food',value:0.3}]));it('handles empty input',()=>expect(totals([]).balance).toBe(0));it('allows over-budget values',()=>expect(percent(120,100)).toBe(120));});
