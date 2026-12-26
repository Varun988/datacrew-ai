import { useEffect, useState, type FormEvent } from 'react'
import { analyzeDataset, type AnalysisResponse } from './services/analyticsApi'
import './styles/workspace.css'
import ResultsDashboard from './components/ResultsDashboard'

const MAX_FILE_BYTES = 10 * 1024 * 1024
const ALLOWED_EXTENSIONS = ['.csv', '.xlsx', '.xls']

type BackendStatus = 'Checking...' | 'Connected' | 'Disconnected'

function App() {
  const [backendStatus, setBackendStatus] = useState<BackendStatus>('Checking...')
  const [file, setFile] = useState<File | null>(null)
  const [question, setQuestion] = useState('Calculate total revenue')
  const [result, setResult] = useState<AnalysisResponse | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    async function checkBackend() {
      try {
        const response = await fetch('/api/v1/health', { signal: controller.signal })
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        setBackendStatus('Connected')
      } catch {
        if (!controller.signal.aborted) setBackendStatus('Disconnected')
      }
    }
    void checkBackend()
    return () => controller.abort()
  }, [])

  function selectFile(selected: File | undefined) {
    setResult(null)
    setError('')
    setFile(null)
    if (!selected) return
    const extension = selected.name.slice(selected.name.lastIndexOf('.')).toLowerCase()
    if (!ALLOWED_EXTENSIONS.includes(extension)) {
      setError('Choose a CSV or Excel file (.csv, .xlsx, .xls).')
      return
    }
    if (selected.size === 0) {
      setError('The selected file is empty.')
      return
    }
    if (selected.size > MAX_FILE_BYTES) {
      setError('The file must be 10 MiB or smaller.')
      return
    }
    setFile(selected)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading) return
    setError('')
    setResult(null)
    if (!file) {
      setError('Select a CSV or Excel dataset first.')
      return
    }
    const trimmed = question.trim()
    if (!trimmed) {
      setError('Enter an analytics question.')
      return
    }
    setLoading(true)
    try {
      setResult(await analyzeDataset(file, trimmed))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Analysis failed. Please retry.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="datacrew-app min-h-screen bg-slate-950 text-slate-100">
      <a href="#main-content" className="dc-skip">Skip to analytics workspace</a>
      <header className="border-b border-slate-800 px-6 py-8">
        <div className="mx-auto max-w-5xl">
          <h1 className="text-3xl font-bold text-blue-400">DataCrew AI</h1>
          <p className="mt-2 text-slate-400">Multi-Agent AI Data Analytics Platform</p>
        </div>
      </header>
      <main id="main-content" className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
        <section className="rounded-xl border border-slate-700 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">System Status</h2>
          <p className="mt-4 flex items-center gap-3" aria-live="polite">
            <span aria-hidden="true" className={`h-3 w-3 rounded-full ${backendStatus === 'Connected' ? 'bg-green-500' : backendStatus === 'Checking...' ? 'bg-yellow-500' : 'bg-red-500'}`} />
            FastAPI Backend: {backendStatus}
          </p>
        </section>

        <section className="rounded-xl border border-slate-700 bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">Agentic Analytics Workspace</h2>
          <p className="mt-2 text-slate-400">Upload a dataset and ask the agents an analytical question.</p>
          <form className="mt-6 space-y-5" aria-busy={loading} onSubmit={(event) => void submit(event)}>
            <div>
              <label htmlFor="dataset" className="mb-2 block font-medium">Dataset (CSV or Excel, max 10 MiB)</label>
              <input id="dataset" type="file" accept=".csv,.xlsx,.xls" disabled={loading}
                onChange={(event) => selectFile(event.currentTarget.files?.[0])}
                className="block w-full rounded-lg border border-slate-600 bg-slate-800 p-3 text-sm file:mr-4 file:rounded-md file:border-0 file:bg-blue-600 file:px-4 file:py-2 file:text-white focus:outline-none focus:ring-2 focus:ring-blue-400" />
              {file && <p className="mt-2 text-sm text-slate-300">Selected: {file.name} ({(file.size / 1024).toFixed(1)} KiB)</p>}
            </div>
            <div>
              <label htmlFor="question" className="mb-2 block font-medium">Analytics question</label>
              <textarea id="question" rows={3} value={question} disabled={loading}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="For example: Calculate total revenue"
                className="w-full rounded-lg border border-slate-600 bg-slate-800 p-3 focus:outline-none focus:ring-2 focus:ring-blue-400" />
            </div>
            <button type="submit" disabled={loading || !file || !question.trim()}
              className="rounded-lg bg-blue-600 px-5 py-3 font-semibold text-white hover:bg-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-400 disabled:cursor-not-allowed disabled:opacity-50">
              {loading ? 'Agents are analyzing...' : 'Analyze Dataset'}
            </button>
          </form>
          {error && <p role="alert" className="mt-5 rounded-lg border border-red-700 bg-red-950 p-4 text-red-200">{error}</p>}
          {loading && <p role="status" className="dc-loading mt-4 text-blue-200"><span className="dc-spinner" aria-hidden="true" />Running the unified agent workflow. This may take a moment.</p>}
        </section>

        {result && <ResultsDashboard result={result} />}
      </main>
    </div>
  )
}

export default App
