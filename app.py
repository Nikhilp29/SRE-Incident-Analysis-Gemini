import os
from pathlib import Path
import streamlit as st
from src.extractor import extract_uploaded_file
from src.pipeline import analyze_report, render_report, save_report, make_cross_incident
from src.registry import INCIDENT_SETS

ROOT=Path(__file__).parent
OUT=ROOT/"output"
OUT.mkdir(exist_ok=True)
st.set_page_config(page_title="SRE Incident Analysis",page_icon="🛠️",layout="wide")
st.title("SRE Incident Analysis Tool")
st.caption("Evidence-first post-incident analysis powered by Google Gemini.")

with st.sidebar:
    set_id=st.selectbox("Assigned incident set",["A","B","C"])
    for inc in INCIDENT_SETS[set_id]:
        with st.expander(f'{inc["provider"]}: {inc["short"]}'):
            st.write(inc["date"])
            st.markdown(f'[Official report]({inc["url"]})')
            if inc.get("secondary_url"): st.markdown(f'[Additional official source]({inc["secondary_url"]})')

if "results" not in st.session_state: st.session_state.results=[]
incident=st.selectbox("Choose incident",INCIDENT_SETS[set_id],
    format_func=lambda x:f'{x["provider"]} — {x["short"]}')
c1,c2=st.columns(2)
with c1:
    provider=st.text_input("Provider",incident["provider"])
    title=st.text_input("Incident title",incident["title"])
    date=st.text_input("Incident date",incident["date"])
    url=st.text_input("Official report URL",incident["url"])
with c2:
    upload=st.file_uploader("Upload official report (PDF, TXT, MD)",type=["pdf","txt","md"])
    st.caption("The app does not scrape URLs. Download the official report and upload it here.")

source=""
if upload:
    try:
        source=extract_uploaded_file(upload)
        st.success(f"Extracted {len(source):,} characters from {upload.name}")
        with st.expander("Preview extracted source text"):
            st.text(source[:10000]+("\n[preview truncated]" if len(source)>10000 else ""))
        st.session_state.source=source
        st.session_state.upload_name=upload.name
    except Exception as e: st.error(str(e))
elif st.session_state.get("source"):
    source=st.session_state.source
    st.info(f'Using uploaded file: {st.session_state.get("upload_name","")}')
model=st.text_input("Gemini model", "gemini-2.5-flash")
api_key=os.getenv("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY","")
if not api_key: st.warning("Set GEMINI_API_KEY in environment or .streamlit/secrets.toml.")
if st.button("Analyze incident with Gemini",type="primary",disabled=not bool(source.strip())):
    if not api_key: st.error("Gemini API key is missing.")
    else:
        with st.spinner("Extracting structured incident analysis..."):
            try:
                result=analyze_report(api_key,model,provider,title,date,url,source)
                st.session_state.results.append(result)
                st.success("Analysis generated. Review all evidence before using it.")
            except Exception as e: st.error(f"Gemini analysis failed: {e}")

st.divider()
st.header("Generated analyses")
if st.session_state.results:
    for i,r in enumerate(st.session_state.results):
        with st.expander(f'{r["provider"]} — {r["incident_title"]}',expanded=i==len(st.session_state.results)-1):
            st.subheader("Summary"); st.write(r.get("summary",""))
            st.subheader("Timeline"); st.dataframe(r.get("timeline",[]),use_container_width=True)
            st.subheader("5-Why evidence")
            for w in r.get("five_whys",[]):
                st.markdown(f'**Why {w.get("why_number")}:** {w.get("why","")}')
                st.caption(f'{w.get("evidence_quote","")} | {w.get("source_reference","")}')
                st.write("Quote found in source" if w.get("evidence_verified") else "Quote not found verbatim — verify manually")
            st.subheader("Process gaps"); st.dataframe(r.get("process_gaps",[]),use_container_width=True)
            st.subheader("CAPA"); st.dataframe(r.get("capa",[]),use_container_width=True)
            st.subheader("SaaS impact"); st.write(r.get("saas_impact",""))
            for a in r.get("saas_preventive_actions",[]): st.write("- "+a)
    if st.button("Save Markdown reports and cross-incident summary",type="primary"):
        paths=[save_report(r,OUT) for r in st.session_state.results]
        cross=make_cross_incident(st.session_state.results)
        (OUT/"cross-incident-summary.md").write_text(cross,encoding="utf-8")
        st.success("Reports saved in output/.")
        for p in paths:
            st.download_button("Download "+p.name,p.read_text(encoding="utf-8"),file_name=p.name,key=str(p))
        st.download_button("Download cross-incident summary",cross,file_name="cross-incident-summary.md")
else: st.info("Upload an official report, then click Analyze incident with Gemini.")
st.caption("A quote match checks text presence only. It does not prove that the quote supports the AI's interpretation.")
