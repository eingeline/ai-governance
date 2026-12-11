import json, os
from html import escape
import pandas as pd
import streamlit as st
from src.config import ROOT, MODEL, COLLECTION
from src.rag.pipeline import run
from src.audit.logger import connect

st.set_page_config(page_title="GovernAI", page_icon="♔", layout="wide")
st.sidebar.title("♔ GovernAI")
page=st.sidebar.radio("Navigate", ["Governance Chatbot", "AI Gap Assessment", "Knowledge Base", "Evaluation Dashboard", "Audit Trail"])
st.sidebar.caption("Model: " + (os.getenv("OPENROUTER_MODEL") or "not configured"))
st.sidebar.caption("Knowledge base: NIST AI 100-1 + AI 600-1")
st.warning(" This tool only covers what is in the knowledge base and does not provide legal or compliance advice. It is intended for educational and research purposes only. ", icon="⚠️")

def show_sources(sources):
    for s in sources:
        m=s["metadata"]
        with st.expander(f"{m['title']} ? page {m['page']} ? {s['id']}"):
            st.write(s['text']); st.link_button("Official source",m['source_url'])

def display(result):
    if result['status'] != 'success': st.info(result.get('message', result['status'])); return
    response=result['response']
    if 'answer' in response:
        st.write(response['answer'])
        for c in response['claims']:
            source_ids = escape(", ".join(c['source_ids']))
            st.markdown(f"{escape(c['statement'])} <span style='color: #82b1ff; font-style: italic;'>[{source_ids}]</span>", unsafe_allow_html=True)
        for r in response['recommendations']: st.write("- " + r)
    else:
        st.write(response['summary'])
        for function in ['GOVERN','MAP','MEASURE','MANAGE']:
            findings=[f for f in response['findings'] if f['framework_function']==function]
            if findings: st.subheader(function)
            for f in findings:
                with st.expander(f"{f['finding_id']} ? {f['priority'].upper()} ? {f['finding_status'].replace('_',' ')}"):
                    for key,value in f.items(): st.write(f"**{key.replace('_',' ').title()}:**", value)
    for limitation in response.get('limitations',[]): st.caption(limitation)
    show_sources(result['sources'])

if page == 'Governance Chatbot':
    st.title('Governance Chatbot')
    st.caption('Try: What are the four NIST AI RMF functions?')
    if st.button('Clear conversation'): st.session_state.messages=[]
    if 'messages' not in st.session_state: st.session_state.messages=[]
    for item in st.session_state.messages:
        with st.chat_message(item['role']):
            if item['role']=='user': st.write(item['text'])
            else: display(item['result'])
    if prompt:=st.chat_input('Ask about AI governance'):
        history=[m['text'] for m in st.session_state.messages if m['role']=='user'][-3:]
        st.session_state.messages.append({'role':'user','text':prompt})
        with st.spinner('Retrieving and assessing sources...'): result=run(prompt,history=history)
        st.session_state.messages.append({'role':'assistant','result':result}); st.rerun()
elif page == 'AI Gap Assessment':
    st.title('AI Gap Assessment')
    with st.form('assessment'):
        fields=['System name','System purpose','Industry or use case','Model or AI technology','Input data types','Level of autonomy','External tools or APIs','Human oversight','Testing and evaluation','Monitoring and incident management','Additional description']
        values={x:st.text_area(x, height=70) for x in fields}
        submitted=st.form_submit_button('Generate preliminary assessment')
    if submitted:
        with st.spinner('Assessing?'): st.session_state.assessment=run(json.dumps({k:v for k,v in values.items() if v}), mode='assessment')
    if 'assessment' in st.session_state:
        result=st.session_state.assessment; display(result)
        if result['status']=='success':
            data=result['response']; st.download_button('Download JSON',json.dumps(data,indent=2),'assessment.json','application/json')
            md='# Preliminary assessment\n\n'+data['summary']+'\n\n'+''.join('## '+f['finding_id']+' ? '+f['risk']+'\n\n'+ '\n'.join('- **'+k.replace('_',' ').title()+':** '+str(v) for k,v in f.items())+'\n\n' for f in data['findings'])
            st.download_button('Download Markdown',md,'assessment.md','text/markdown')
elif page == 'Knowledge Base':
    st.title('Knowledge Base')
    manifest=json.loads((ROOT/'data/source_manifest.json').read_text(encoding='utf-8'))
    for d in manifest: st.write(f"**{d['title']}** ? {d['version']} ? [{d['document_id']}]({d['source_url']})")
    st.caption('Embedding model: '+MODEL)
    try:
        import chromadb
        col=chromadb.PersistentClient(path=str(ROOT/'data/vector_store')).get_collection(COLLECTION)
        st.success(f'Initialized: {col.count()} indexed chunks')
    except Exception: st.info('Not initialized. Run the download and ingestion commands in the README.')
    q=st.text_input('Search indexed guidance')
    if q and st.button('Search'):
        from src.assurance.guardrails import sensitive
        from src.rag.retriever import retrieve
        if sensitive(q): st.warning('Potentially sensitive information detected; remove it before searching.')
        else:
            try:
                hits=retrieve(q)
                st.caption('Cosine distance is a retrieval relevance indicator, not factual confidence.')
                for h in hits:
                    st.write(f"Distance: {h['distance']:.3f}"); show_sources([h])
            except Exception: st.error('Knowledge base unavailable. Initialize it first.')
elif page == 'Evaluation Dashboard':
    st.title('Evaluation Dashboard')
    path=ROOT/'results/evaluation_summary.json'
    if not path.exists(): st.info('No evaluation results yet. Run the evaluation script with synthetic test data and review its results manually.')
    else: st.json(json.loads(path.read_text(encoding='utf-8')))
else:
    st.title('Audit Trail')
    with connect() as db: df=pd.read_sql_query('SELECT * FROM audit ORDER BY timestamp DESC',db)
    for col in ['mode','prompt_version','validation','status']:
        choices=['All']+sorted(df[col].dropna().unique().tolist())
        selection=st.selectbox(col.replace('_',' ').title(),choices)
        if selection!='All': df=df[df[col]==selection]
    date=st.text_input('UTC date filter (YYYY-MM-DD)')
    if date: df=df[df.timestamp.str.startswith(date)]
    st.dataframe(df, width='stretch'); st.download_button('Export sanitized CSV',df.to_csv(index=False),'audit.csv','text/csv')
