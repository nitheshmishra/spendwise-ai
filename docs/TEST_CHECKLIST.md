# Manual feature checklist

Run with fictional transactions. Each check should pass locally and on deployed services.

| Feature | Steps | Expected |
|---|---|---|
| Register | Create account with fictional email and password | Dashboard opens |
| Login | Sign out, sign in again | Existing data reappears |
| Invalid login | Enter wrong password | Error, no dashboard |
| Duplicate registration | Reuse existing email | Conflict message |
| Isolated accounts | Register different email in private window | No first-account data |
| Demo | Empty account, Load demo data | 9 transactions, 3 budgets, 2 goals |
| Dashboard | Select current month | Income ₹60,000; expenses ₹28,800; net ₹31,200 (demo) |
| Add | Add expense Food ₹250, date in selected month | Chart, expense total and table update |
| Edit | Edit same amount to ₹300 | Totals update |
| Delete | Delete and confirm | Row removed |
| Filters | Search note, select expense | Matching rows only |
| Budget | Create Health budget; add Health expense | Progress reflects monthly expense |
| Budget duplicate | Same category and month | Conflict message |
| Goal | Add laptop target and saved amount, then edit saved | Progress updates |
| CSV export | Transactions → Export all CSV | Download with expected columns, all months |
| CSV import | Import sample CSV in docs | Rows appear for December 2026; choose that month |
| Invalid CSV | Include negative or malformed amount | Reject batch, no partial rows |
| AI local | Analyze with no key | Local spending summary |
| Gemini | Set key and supported model, restart, click Analyze | Gemini-generated text if available; else fallback |
| Theme | Toggle sidebar light/dark; reload | Preference retained |
| Mobile | Browser device mode or phone, open menu | Accessible navigation, no page-level horizontal overflow |
| Session | Wait token expiry or sign out | Sign in required |
| Deploy | Vercel → Render → Neon | New account and persistence on reload |

Demo numbers: expenses are 14,500 + 4,200 + 1,800 + 3,200 + 2,400 + 1,200 + 1,500 = ₹28,800.
Do not repeatedly import the same CSV unless duplicate entries are intended; CSV import adds new rows, not synchronization.
