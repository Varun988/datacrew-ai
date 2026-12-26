import { useEffect, useState } from 'react'
import WorkspacePage from './WorkspacePage'
import './styles/site.css'

type Page = 'home' | 'about' | 'features' | 'architecture' | 'workspace'
const pages: Page[] = ['home', 'about', 'features', 'architecture', 'workspace']
const labels: Record<Page, string> = { home: 'Home', about: 'About', features: 'Features', architecture: 'Architecture', workspace: 'Workspace' }
function getPage(): Page {
  const candidate = window.location.hash.replace(/^#\/?/, '').split('/')[0]
  return pages.includes(candidate as Page) ? candidate as Page : 'home'
}
function NavLink({ page, current, onClick }: { page: Page; current: Page; onClick: () => void }) {
  return <a href={`#/${page}`} onClick={onClick} aria-current={current === page ? 'page' : undefined}>{labels[page]}</a>
}
const agents = [
  ['Supervisor', 'Plans and routes analysis tasks to specialized workers.'],
  ['Discovery & Quality', 'Profiles datasets and surfaces quality considerations.'],
  ['SQL Analyst', 'Computes tabular metrics using DuckDB.'],
  ['Statistics', 'Produces deterministic descriptive statistics.'],
  ['Validator', 'Checks analytical outputs independently.'],
  ['Visualization', 'Prepares chart specifications for Plotly.'],
  ['Insights', 'Turns verified evidence into readable findings and caveats.'],
]
export default function App() {
  const [page, setPage] = useState<Page>(getPage)
  const [menuOpen, setMenuOpen] = useState(false)
  useEffect(() => {
    const change = () => { setPage(getPage()); setMenuOpen(false); window.scrollTo({ top: 0, behavior: 'instant' }) }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  return <div className="dc-site">
    <a className="dc-site-skip" href="#dc-content" onClick={(event) => { event.preventDefault(); document.getElementById('dc-content')?.focus() }}>Skip to content</a>
    <header className="dc-site-header"><div className="dc-site-navwrap">
      <a href="#/home" className="dc-brand" aria-label="DataCrew AI home"><span className="dc-brand-mark">D<span>✦</span></span><span>DataCrew <strong>AI</strong></span></a>
      <button type="button" className="dc-menu-toggle" aria-expanded={menuOpen} aria-controls="dc-nav" onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? 'Close menu' : 'Menu'}</button>
      <nav id="dc-nav" aria-label="Main navigation" className={menuOpen ? 'dc-nav dc-nav-open' : 'dc-nav'}>
        {pages.map(p => <NavLink key={p} page={p} current={page} onClick={() => setMenuOpen(false)} />)}
      </nav>
      <a className="dc-header-cta" href="#/workspace">Launch workspace <span aria-hidden="true">↗</span></a>
    </div></header>
    <main id="dc-content" tabIndex={-1}>
      {page === 'home' && <>
        <section className="dc-hero"><div className="dc-hero-glow" aria-hidden="true" /><div className="dc-container dc-hero-inner">
          <span className="dc-eyebrow"><span className="dc-dot" /> Multi-agent analytics platform</span>
          <h1>Meet your AI-powered <em>data team.</em></h1>
          <p>Upload a dataset, ask a business question, and let specialized AI agents collaborate to analyze, validate, visualize, and explain the results.</p>
          <div className="dc-actions"><a className="dc-button dc-button-primary" href="#/workspace">Try the workspace <span aria-hidden="true">→</span></a><a className="dc-button dc-button-outline" href="#/architecture">Explore the architecture</a></div>
          <div className="dc-hero-tags"><span>FastAPI + LangGraph</span><span>DuckDB analytics</span><span>Evidence-grounded insights</span></div>
        </div></section>
        <section className="dc-container dc-section"><div className="dc-section-head"><span className="dc-kicker">WHAT IT DOES</span><h2>From raw data to useful answers</h2><p>One workflow connects specialized agents, deterministic computations, and clear reporting.</p></div>
          <div className="dc-card-grid">{[
            ['01', 'Ask', 'Upload a CSV or Excel dataset and describe what you want to understand.'],
            ['02', 'Analyze', 'Specialized workers profile data and run SQL or statistical analysis.'],
            ['03', 'Validate', 'Independent checks distinguish supported findings from uncertain results.'],
            ['04', 'Understand', 'Explore results, charts, execution traces, and AI-generated insights.'],
          ].map(([num,title,desc]) => <article className="dc-feature-card" key={num}><span className="dc-card-number">{num}</span><h3>{title}</h3><p>{desc}</p></article>)}</div>
        </section>
        <section className="dc-container dc-callout"><div><span className="dc-kicker">BUILT TO SHOW THE WORK</span><h2>Not just a chatbot. A coordinated analytics workflow.</h2><p>See which agents participated and inspect the underlying analytical outputs.</p></div><a className="dc-button dc-button-primary" href="#/features">View capabilities →</a></section>
      </>}
      {page === 'about' && <section className="dc-container dc-page dc-about-page">
        <span className="dc-kicker">ABOUT THE PROJECT</span>
        <h1>Meet DataCrew AI</h1>
        <p className="dc-lead">A multi-agent data analytics application that turns natural-language questions into traceable analysis. Instead of relying on one general-purpose chatbot, DataCrew AI coordinates specialized agents for profiling, computation, validation, visualization, and interpretation.</p>
        <div className="dc-about-highlights" aria-label="Project at a glance">
          <div><strong>Multi-agent</strong><span>LangGraph orchestration</span></div>
          <div><strong>Tool-grounded</strong><span>DuckDB and statistics</span></div>
          <div><strong>Inspectable</strong><span>Results and execution trace</span></div>
        </div>
        <div className="dc-about-section"><span className="dc-kicker">THE WHY</span><h2>The problem we're solving</h2>
          <p>Business questions sound simple: “What is total revenue?” or “Which region performs best?” Getting a trustworthy answer is less simple. Someone must understand the data, select a suitable calculation, check the output, and explain what it means.</p>
          <p>DataCrew AI brings these steps into one workflow, while keeping the computed evidence visible. The goal is to help people explore datasets without hiding the analytical work behind a single AI response.</p>
        </div>
        <div className="dc-about-section"><span className="dc-kicker">THE EXPERIENCE</span><h2>How it works</h2>
          <ol className="dc-about-steps">
            <li><span>01</span><div><h3>Upload a dataset</h3><p>Start with a CSV or Excel file, up to 10 MiB.</p></div></li>
            <li><span>02</span><div><h3>Ask a question</h3><p>Use plain language, such as “Calculate total revenue” or “Show revenue by region.”</p></div></li>
            <li><span>03</span><div><h3>Let agents coordinate</h3><p>The supervisor routes tasks to the relevant analytical workers. SQL and statistics use deterministic computation where applicable.</p></div></li>
            <li><span>04</span><div><h3>Review the evidence</h3><p>Inspect computed values, validation status, charts, execution order, and explanatory findings or caveats when returned.</p></div></li>
          </ol>
        </div>
        <div className="dc-about-section"><span className="dc-kicker">THE ENGINEERING</span><h2>Why multiple agents?</h2>
          <p>Different tasks require different tools and checks. The supervisor coordinates specialists rather than asking one model to calculate, verify, and narrate everything. This separation makes it easier to inspect which work was performed and distinguish deterministic results from AI-generated interpretation.</p>
          <div className="dc-about-pillars">
            <article className="dc-panel"><h3>Orchestration</h3><p>LangGraph coordinates task routing and agent handoffs.</p></article>
            <article className="dc-panel"><h3>Computation</h3><p>DuckDB and statistical functions perform analytical operations on the data.</p></article>
            <article className="dc-panel"><h3>Validation</h3><p>A separate validation stage reports whether applicable outputs passed checks.</p></article>
            <article className="dc-panel"><h3>Interpretation</h3><p>AI-generated insights summarize supported findings and limitations.</p></article>
          </div>
        </div>
        <div className="dc-about-section"><span className="dc-kicker">TECH STACK</span><h2>Built end to end</h2>
          <div className="dc-about-tech">
            <div><strong>Frontend</strong><p>React, TypeScript, Vite, Tailwind CSS, Plotly</p></div>
            <div><strong>API & orchestration</strong><p>FastAPI, LangGraph, Python</p></div>
            <div><strong>Analytics & models</strong><p>DuckDB, deterministic statistics, Groq-hosted LLM</p></div>
            <div><strong>Development & testing</strong><p>GitHub Codespaces, pytest, Vitest, React Testing Library</p></div>
          </div>
        </div>
        <div className="dc-about-section"><span className="dc-kicker">REAL EXAMPLE</span><h2>What a result looks like</h2>
          <div className="dc-about-example"><div><small>Example question</small><strong>Calculate total revenue</strong><p>On the sample sales dataset used in development, the SQL analyst returned <b>145,000</b>. The interface also displayed a verified validation status and an execution trace: Supervisor → SQL Analyst → Validator.</p></div><div className="dc-about-example-value"><span>Sample result</span><strong>145,000</strong><small>From a development test dataset, not a universal benchmark</small></div></div>
        </div>
        <div className="dc-note"><strong>Current scope:</strong> DataCrew AI is an evolving portfolio prototype, not a production-ready or multi-tenant service. Model-based insights can be fallible; review the underlying data and validation evidence before relying on a result.</div>
        <div className="dc-about-cta"><div><h2>See the agents in action</h2><p>Try a question with your own dataset, or explore how the workflow is designed.</p></div><div className="dc-actions"><a className="dc-button dc-button-primary" href="#/workspace">Open workspace →</a><a className="dc-button dc-button-outline" href="#/architecture">View architecture</a></div></div>
      </section>}
      {page === 'features' && <section className="dc-container dc-page"><span className="dc-kicker">CAPABILITIES</span><h1>What can DataCrew AI do?</h1><p className="dc-lead">A practical interface for asking questions about uploaded datasets and reviewing how answers were produced.</p><div className="dc-card-grid dc-three">{[
        ['Dataset ingestion', 'Upload CSV or Excel files (up to 10 MiB).'],['Data profiling', 'Inspect schema and data-quality signals.'],['SQL analytics', 'Compute sums, counts, and grouped aggregations with DuckDB.'],['Statistics', 'Generate descriptive statistics from data.'],['Independent validation', 'Review validation status when the workflow returns it.'],['Visual insights', 'Display Plotly charts and evidence-based summaries.'],['Execution trace', 'See the reported agent sequence and technical API details.'],
      ].map(([title,desc]) => <article className="dc-feature-card" key={title}><span className="dc-mini-icon">✦</span><h2>{title}</h2><p>{desc}</p></article>)}</div><div className="dc-bottom-action"><a className="dc-button dc-button-primary" href="#/workspace">Open analytics workspace →</a></div></section>}
      {page === 'architecture' && <section className="dc-container dc-page"><span className="dc-kicker">UNDER THE HOOD</span><h1>How the agents work together</h1><p className="dc-lead">LangGraph orchestrates specialized workers around a shared analytics workflow, with FastAPI serving the frontend and DuckDB powering SQL computations.</p><div className="dc-flow"><div>React + TypeScript <small>Frontend</small></div><span aria-hidden="true">↓</span><div>FastAPI <small>Unified analysis endpoint</small></div><span aria-hidden="true">↓</span><div>LangGraph supervisor <small>Task routing and orchestration</small></div><span aria-hidden="true">↓</span><div>Specialized agents <small>Analysis · Validation · Insights</small></div></div><h2 className="dc-subheading">Agent responsibilities</h2><div className="dc-card-grid dc-three">{agents.map(([name,desc]) => <article className="dc-feature-card" key={name}><h3>{name}</h3><p>{desc}</p></article>)}</div><div className="dc-note">Technology: React, TypeScript, Vite, FastAPI, LangGraph, Groq, DuckDB, PostgreSQL (optional checkpointing), Plotly.</div></section>}
      {page === 'workspace' && <div className="dc-workspace"><div className="dc-container dc-workspace-intro"><span className="dc-kicker">LIVE ANALYTICS</span><h1>Analytics workspace</h1><p>Upload a dataset and ask your agents a question.</p></div><WorkspacePage /></div>}
    </main>
    <footer className="dc-site-footer"><div className="dc-container"><span>DataCrew AI <span className="dc-muted">· Multi-agent analytics portfolio project</span></span><a href="#/about">About the project →</a></div></footer>
  </div>
}
