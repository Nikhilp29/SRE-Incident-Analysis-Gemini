# SRE Incident Analysis Tool — Gemini

A Streamlit app for the uploaded SRE hands-on assessment. Upload an official post-incident report as PDF, TXT or Markdown. Gemini drafts summary, timeline, evidence-backed five whys, process gaps, CAPA and SaaS preventive actions.

## Run (under 3 commands)

Windows PowerShell:

```powershell
python -m venv .venv; .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt; streamlit run app.py
```

Open the local URL shown by Streamlit, normally http://localhost:8501.

## Gemini setup
1. Create an API key in Google AI Studio.
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
3. Put your key in `GEMINI_API_KEY`. Alternatively set that environment variable.
4. Never commit `.streamlit/secrets.toml` or an API key.

Default model: `gemini-2.5-flash`. Change it in the UI if your account supports a different Gemini model.

## Workflow
1. Choose assigned set A, B or C.
2. Select the incident metadata (or edit it for an unseen incident).
3. Download the official report and upload its PDF/TXT/MD.
4. Click Analyze incident with Gemini.
5. Review the analysis and evidence status.
6. Repeat for all three assigned incidents.
7. Save Markdown reports and cross-incident summary in `output/`.

## Assessment mapping
- Summary: failure, date, duration and affected parties where stated.
- Timeline: trigger, detection, mitigation and recovery with source timestamps.
- Five Whys: up to five linked causal steps, each requesting an exact quote and reference.
- Process gaps: the eight taxonomy categories in the brief.
- CAPA: type, action, gap, proposed owner role, priority and verification.
- What-if: SaaS impact and exactly three preventive actions.
- Markdown output in `output/`; cross-incident summary included.

## Engineering choices and limitations
- Gemini creates a structured draft; a human must validate all facts and reasoning.
- Exact quote matching checks whether text occurs in the uploaded source; it does not prove semantic support.
- Scanned PDFs need OCR first. This version uses PyMuPDF for selectable PDF text.
- The first 90,000 extracted characters are sent to Gemini. The report flags truncation.
- The app accepts uploaded reports; it does not fetch URLs.
- CAPA owner roles are proposed, not provider-confirmed.
- API quotas, availability and possible charges depend on your Google AI Studio account.
