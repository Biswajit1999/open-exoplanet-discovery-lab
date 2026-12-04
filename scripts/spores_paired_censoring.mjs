// Paired finite-grid sensitivity audit, 2026-12-04; AI-assisted, review required.
// Run: node scripts/spores_paired_censoring.mjs [CSV path]
// Input: frozen derived injection/recovery table, not new RV observations.
// Source blob a4eec2fea2afced14e987c3618859ca03772fb45, base commit 9a7d2ce506afd80531891c6ae80caa4138c860e2.
// Grid bounds inherited from research/SPORES_CENSORING_AUDIT_2026-12-02.md.
// Compare each target to its own instrument-correlated circular reference.
// Before computation: use all 26 targets; bracketed=point, left=[0,.25*p],
// right=[20*p,infinity]. For positive K50, conservative ratio endpoints
// are numerator lower/denominator upper and numerator upper/denominator lower.
// Median endpoint bounds are identification bounds, not confidence intervals.
// Ratios strictly above 1 indicate worse sensitivity; ties/ambiguous retained.
// Ignores Monte Carlo error, nonmonotonic recovery, shared data and model uncertainty.
// Search 2026-12-04: SPORES HWO II radial velocity sensitivity Harada AJ 170 343
// injection recovery VizieR; ADS web-index search. Catalogue verified at
// https://vizier.cfa.harvard.edu/cgi-bin/VizieR-3?-source=J%2FAJ%2F170%2F343
// Original study establishes archival RV sensitivity; this audit is conditional
// on the repository's derived models, not a new planet search or novelty claim.
// The prior audit bounds unpaired model medians; here we bound the median paired ratio.
import {readFileSync} from 'node:fs';
function parse(s){const [h,...lines]=s.trim().split(/\r?\n/);const keys=h.split(",");return lines.map(l=>{if(l.includes('"'))throw Error("quoted CSV requires parser");const a=l.split(",");if(a.length!==keys.length)throw Error("bad row");return Object.fromEntries(keys.map((k,i)=>[k,a[i]]))})}
function interval(r){const p=Number(r.published_k50_mps);if(!(p>0&&Number.isFinite(p)))throw Error("invalid grid");if(r.k50_status==="bracketed"){const k=Number(r.k50_mps);if(!r.k50_mps||!(k>=0.25*p-1e-9&&k<=20*p+1e-9))throw Error("invalid bracket");return [k,k]}if(r.k50_status==="left_censored_at_grid")return [0,.25*p];if(r.k50_status==="right_censored_above_grid")return [20*p,Infinity];throw Error("unknown status")}
function ratio(a,b){return [b[1]===Infinity?0:a[0]/b[1],b[0]===0?Infinity:a[1]/b[0]]}
function median(a){const s=[...a].sort((a,b)=>a-b);const n=s.length;return n%2?s[(n-1)/2]:(s[n/2-1]+s[n/2])/2}
function audit(rows){const ref="instrument_correlated_circular";const models=[...new Set(rows.map(r=>r.model))];const targets=[...new Set(rows.map(r=>r.target))];const lookup=new Map(rows.map(r=>[r.target+"|"+r.model,r]));if(lookup.size!==rows.length||rows.length!==models.length*targets.length||!models.includes(ref))throw Error("incomplete grid");return models.filter(m=>m!==ref).map(model=>{const bounds=targets.map(t=>{const a=lookup.get(t+"|"+model),b=lookup.get(t+"|"+ref);if(a.published_k50_mps!==b.published_k50_mps||a.mhz_period_days!==b.mhz_period_days)throw Error("mismatched target");return ratio(interval(a),interval(b))});return {model,n:bounds.length,median_lower:median(bounds.map(b=>b[0])),median_upper:median(bounds.map(b=>b[1])),definitely_higher:bounds.filter(b=>b[0]>1).length,definitely_lower:bounds.filter(b=>b[1]<1).length,exact_tie:bounds.filter(b=>b[0]===1&&b[1]===1).length,unresolved:bounds.filter(b=>b[0]<=1&&b[1]>=1&&!(b[0]===1&&b[1]===1)).length}})}
function test(){const eq=(a,b)=>{if(a!==b)throw Error(`${a} != ${b}`)};eq(ratio([2,4],[1,2])[0],1);eq(ratio([2,4],[1,2])[1],4);eq(ratio([0,2],[0,3])[1],Infinity);eq(ratio([2,Infinity],[4,Infinity])[0],0);eq(median([1,3,2,4]),2.5);eq(median([1,Infinity]),Infinity);eq(interval({published_k50_mps:"2",k50_status:"right_censored_above_grid"})[0],40)}
test();
const rows=parse(readFileSync(process.argv[2] ?? new URL('../results/spores_hwo_robustness_2026-10-12/target_k50_k90.csv',import.meta.url),'utf8'));
const result=audit(rows);
console.log(JSON.stringify(result,(_,v)=>v===Infinity?"unbounded":v,2));
// Identical calculation and analytic tests executed in JavaScript on pinned CSV.
// Output: [{"model":"global_white_circular","n":26,"median_lower":1.3593544137022397,"median_upper":1.8028947368421053,"definitely_higher":22,"definitely_lower":2,"exact_tie":0,"unresolved":2},{"model":"instrument_white_circular","n":26,"median_lower":0.9671957671957672,"median_upper":0.9893617021276596,"definitely_higher":1,"definitely_lower":13,"exact_tie":10,"unresolved":2},{"model":"instrument_correlated_eccentric","n":26,"median_lower":1.0861111111111112,"median_upper":1.0907131661442007,"definitely_higher":22,"definitely_lower":2,"exact_tie":0,"unresolved":2},{"model":"leave_dominant_correlated_circular","n":26,"median_lower":1.3717325227963526,"median_upper":1.4160326086956523,"definitely_higher":25,"definitely_lower":0,"exact_tie":0,"unresolved":1}]
