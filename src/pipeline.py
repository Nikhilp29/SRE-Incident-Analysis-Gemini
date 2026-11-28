import json,re
from pathlib import Path
from google import genai
from google.genai import types

GAPS=["Change management","Testing & validation","Configuration management","Architecture / blast radius","Capacity & load","Detection & observability","Incident response & recovery","Communication"]

def _parse(text):
    text=text.strip()
    text=re.sub(r"^```(?:json)?\s*","",text)
    text=re.sub(r"\s*```$","",text)
    return json.loads(text)

def analyze_report(api_key,model,provider,title,date,url,source):
    client=genai.Client(api_key=api_key)
    limit=90000
    truncated=len(source)>limit
    prompt=f"""
You are an SRE post-incident analyst. Use ONLY the official report text below.
Do not invent facts, exact times, duration, affected parties, root causes or actions.
Return valid JSON only, using this schema:
{{
"summary":"what failed, when, duration, affected parties; say Not stated if absent",
"timeline":[{{"timestamp":"","stage":"Trigger|Detection|Mitigation|Recovery|Other","event":"","evidence_quote":"","source_reference":""}}],
"five_whys":[{{"why_number":1,"why":"","evidence_quote":"","source_reference":"","causal_status":"Report-supported|Analyst inference|Not established"}}],
"process_gaps":[{{"category":"","gap":"","evidence_quote":"","source_reference":"","confidence":"High|Medium|Low"}}],
"capa":[{{"id":"CAPA-01","type":"Corrective|Preventive","action":"","gap_addressed":"","owner_role":"Proposed role","priority":"P1|P2|P3","verification":""}}],
"saas_impact":"", "saas_preventive_actions":["exactly 3 actions"],
"limitations_or_unknowns":[""]
}}
Metadata: provider={provider}; incident={title}; date={date}; official_url={url}.
Rules:
- Up to 5 connected Whys, from symptom to systemic design/process cause.
- Every Why needs a short exact quote copied from source and a section/page reference if available.
- Do not invent evidence. If unsupported, label inference/not established and explain.
- Timeline uses exact timestamps/time zones only if source states them. Do not invent time-of-day.
- Process gap category must be exactly one of: {", ".join(GAPS)}.
- CAPA owners are proposed roles, not provider-named owners. Include priority and measurable verification.
- Include corrective and preventive actions where source and analysis justify them.
- Explain dependent SaaS impact and exactly three preventive actions.
- If source is incomplete, disclose it in limitations.
SOURCE TEXT (truncated={truncated}, total_chars={len(source)}):
{source[:limit]}
"""
    response=client.models.generate_content(model=model,contents=prompt,config=types.GenerateContentConfig(temperature=0.1,response_mime_type="application/json"))
    result=_parse(response.text)
    result.update({"provider":provider,"incident_title":title,"incident_date":date,"source_url":url,"source_truncated_for_model":truncated,"source_characters":len(source)})
    normalized=re.sub(r"\s+"," ",source).casefold()
    for w in result.get("five_whys",[]):
        q=re.sub(r"\s+"," ",str(w.get("evidence_quote",""))).strip()
        w["evidence_verified"]=bool(q and q.casefold() in normalized)
    for e in result.get("timeline",[]):
        q=re.sub(r"\s+"," ",str(e.get("evidence_quote",""))).strip()
        e["evidence_verified"]=bool(q and q.casefold() in normalized)
    return result

def render_report(d):
    L=[f'# Incident Analysis: {d["provider"]} — {d["incident_title"]}',"",
       f'**Date:** {d["incident_date"]}',f'**Official source:** {d["source_url"]}',"",
       "> Gemini-generated draft. Verify all facts and interpretations against the official report.","",
       "## 1. Summary",d.get("summary",""),"",
       "## 2. Timeline","","| Timestamp | Stage | Event | Evidence quote | Source reference |","|---|---|---|---|---|"]
    for e in d.get("timeline",[]):
        L.append("| "+" | ".join(str(e.get(k,"")).replace("|","\\|").replace("\n"," ") for k in ["timestamp","stage","event","evidence_quote","source_reference"])+" |")
    L += ["","## 3. Five-Why analysis",""]
    for w in d.get("five_whys",[]):
        L += [f'**Why {w.get("why_number")}:** {w.get("why","")}',f'- Causal status: {w.get("causal_status","")}',f'- Evidence: "{w.get("evidence_quote","")}"',f'- Reference: {w.get("source_reference","")}',f'- Exact quote found in source: {w.get("evidence_verified",False)}',""]
    L += ["## 4. Process gaps","","| Category | Gap | Evidence | Reference | Confidence |","|---|---|---|---|---|"]
    for g in d.get("process_gaps",[]):
        L.append("| "+" | ".join(str(g.get(k,"")).replace("|","\\|") for k in ["category","gap","evidence_quote","source_reference","confidence"])+" |")
    L += ["","## 5. CAPA","","| ID | Type | Action | Gap addressed | Owner role | Priority | Verification |","|---|---|---|---|---|---|---|"]
    for c in d.get("capa",[]):
        L.append("| "+" | ".join(str(c.get(k,"")).replace("|","\\|") for k in ["id","type","action","gap_addressed","owner_role","priority","verification"])+" |")
    L += ["","## 6. What if this hit our SaaS?",d.get("saas_impact",""),"","### Three preventive actions"]
    L += ["- "+str(x) for x in d.get("saas_preventive_actions",[])]
    L += ["","## 7. Limitations and unknowns"]+["- "+str(x) for x in d.get("limitations_or_unknowns",[])]
    L += ["","## 8. Validation checklist","- [ ] Check all dates, times, duration and affected services","- [ ] Verify every quote and reference","- [ ] Challenge unsupported causal inferences","- [ ] Validate gap classification and CAPA",""]
    if d.get("source_truncated_for_model"): L.insert(6,f'> WARNING: {d["source_characters"]} source characters; only first 90,000 sent to Gemini.')
    return "\n".join(L)

def save_report(d,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    slug=re.sub(r"[^a-z0-9]+","-",d["provider"].lower()).strip("-")
    year=re.search(r"20\d{2}",d.get("incident_date",""))
    path=out/f'{slug}-{year.group(0) if year else "undated"}.md'
    path.write_text(render_report(d),encoding="utf-8")
    return path

def make_cross_incident(items):
    from collections import Counter
    counts=Counter(g.get("category") for x in items for g in x.get("process_gaps",[]) if g.get("category"))
    L=["# Cross-Incident Summary","",f"**Incidents analysed:** {len(items)}","","| Provider | Incident | Date |","|---|---|---|"]
    for x in items: L.append(f'| {x["provider"]} | {x["incident_title"]} | {x["incident_date"]} |')
    L += ["","## Repeating process-gap categories",""]
    L += [f"- **{k}:** identified in {v} analysis/analyses." for k,v in counts.most_common()] or ["No categories returned."]
    L += ["","## Interpretation","Repeated categories may indicate common reliability weaknesses, but category counts alone do not prove a shared root cause. Compare incident evidence and technical context.","","## SaaS review questions","- Are critical dependencies isolated?","- Are changes staged, validated and reversible?","- Do alerts detect customer impact end to end?","- Can we recover and communicate if the primary control plane fails?",""]
    return "\n".join(L)
