import type { AnalysisResponse } from '../services/analyticsApi'
import { lazy, Suspense } from 'react'
import StatisticsInsights from './StatisticsInsights'
import AdvancedSQLTable from './AdvancedSQLTable'

const AnalyticsChart = lazy(() => import('./AnalyticsChart'))

type JsonObject = Record<string, unknown>

function asObject(value: unknown): JsonObject | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as JsonObject : null
}

function printable(value: unknown): string {
  if (value === null || value === undefined) return 'Not available'
  if (typeof value === 'number') return Number.isFinite(value) ? value.toLocaleString('en-US', { maximumFractionDigits: 6 }) : 'Not available'
  return String(value)
}

function agentLabel(name: string): string {
  const labels: Record<string, string> = {
    supervisor: 'Supervisor', sql_analyst: 'SQL Analyst', validator: 'Validator',
    discovery: 'Discovery', quality: 'Quality', statistics: 'Statistics',
    visualization: 'Visualization', insights: 'Insights',
  }
  return labels[name] ?? name.replace(/_/g, ' ')
}

export default function ResultsDashboard({ result }: { result: AnalysisResponse }) {
  const sql = asObject(result.sql)
  const advancedPlan = asObject(asObject(result.plan)?.advanced_sql)
  const rows = Array.isArray(sql?.rows) ? sql.rows : []
  const firstRow = asObject(rows[0])
  const rawMetric = firstRow?.result
  const hasMetric = typeof rawMetric === 'number' && Number.isFinite(rawMetric)
  const validation = asObject(result.validation)
  const status = typeof validation?.status === 'string' ? validation.status : 'Not available'
  const verified = status.toLowerCase() === 'verified'
  const trace = Array.isArray(result.trace) ? result.trace.filter((v): v is string => typeof v === 'string') : []
  const operation = typeof sql?.operation === 'string' ? sql.operation.toUpperCase() : 'Analytics'
  const column = typeof sql?.column === 'string' ? sql.column : ''
  const groupBy = typeof sql?.group_by === 'string' ? sql.group_by : null
  const rawSections = ['dataset_profile', 'discovery', 'quality', 'sql', 'statistics', 'visualization', 'validation', 'insights', 'trace'] as const

  return (
    <section className="rounded-xl border border-slate-700 bg-slate-900 p-6" aria-label="Analysis results">
      <h2 className="text-xl font-semibold">Analysis Results</h2>
      <p className="mt-2 break-words text-slate-300">{result.question}</p>
      {(sql || validation) && (
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          {sql && (
            <div className="rounded-xl border border-blue-800 bg-blue-950/40 p-5">
              <p className="text-sm font-medium text-blue-200">{column ? `${operation} of ${column}` : 'SQL result'}</p>
              <p className="mt-3 break-all text-3xl font-bold text-white">{hasMetric && !groupBy ? printable(rawMetric) : rows.length ? `${rows.length} result row${rows.length === 1 ? '' : 's'}` : 'No result rows'}</p>
              <p className="mt-2 text-xs text-slate-400">{groupBy ? `Grouped by ${groupBy}; see values below.` : 'Value returned by the analytics worker'}</p>
            </div>
          )}
          {validation && (
            <div className="rounded-xl border border-slate-700 bg-slate-800 p-5">
              <p className="text-sm font-medium text-slate-300">Independent validation</p>
              <p className={`mt-3 inline-flex rounded-full px-3 py-1 text-sm font-semibold ${verified ? 'bg-green-900 text-green-200' : 'bg-amber-900 text-amber-200'}`}>
                {verified ? '✓ Verified' : status}
              </p>
              <p className="mt-3 text-xs text-slate-400">Verification is reported by the backend, not recomputed in the browser.</p>
            </div>
          )}
        </div>
      )}
      {sql && advancedPlan && <AdvancedSQLTable sql={sql} plan={advancedPlan} />}
      {sql && groupBy && rows.length > 0 && (
        <section className="mt-5 overflow-hidden rounded-xl border border-slate-700 bg-slate-800 p-5" aria-label="Grouped SQL results">
          <h3 className="font-semibold">Grouped results</h3>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-64 text-left text-sm">
              <thead><tr className="border-b border-slate-600 text-slate-300"><th scope="col" className="px-3 py-2">{groupBy}</th><th scope="col" className="px-3 py-2 text-right">{operation} {column}</th></tr></thead>
              <tbody>
                {rows.map((item, index) => {
                  const row = asObject(item)
                  const group = row?.group_value
                  const value = row?.result
                  return <tr key={index} className="border-b border-slate-700 last:border-0">
                    <td className="break-words px-3 py-2">{group === null || group === undefined ? '(missing)' : String(group)}</td>
                    <td className="px-3 py-2 text-right tabular-nums">{printable(value)}</td>
                  </tr>
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <div className="mt-6 rounded-xl border border-slate-700 bg-slate-800 p-5">
        <h3 className="font-semibold">Agent execution</h3>
        {trace.length ? (
          <ol className="mt-4 flex flex-wrap items-center gap-2" aria-label="Agent execution trace">
            {trace.map((agent, index) => (
              <li key={`${index}-${agent}`} className="flex items-center gap-2">
                {index > 0 && <span aria-hidden="true" className="text-slate-400">→</span>}
                <span className="rounded-lg border border-slate-600 bg-slate-900 px-3 py-2 text-sm">{index + 1}. {agentLabel(agent)}</span>
              </li>
            ))}
          </ol>
        ) : <p className="mt-2 text-sm text-slate-400">No execution trace returned.</p>}
        <p className="mt-3 text-xs text-slate-400">The trace shows reported execution order, not agent duration.</p>
      </div>
      <StatisticsInsights statistics={result.statistics} insights={result.insights} />
      {result.visualization !== null && result.visualization !== undefined && (
        <Suspense fallback={<div role="status" className="mt-6 rounded-xl border border-slate-700 bg-slate-800 p-5 text-slate-300">Loading interactive chart...</div>}>
          <AnalyticsChart visualization={result.visualization} />
        </Suspense>
      )}
      <details className="mt-5 rounded-xl border border-slate-700 bg-slate-800 p-4">
        <summary className="cursor-pointer font-semibold">Technical details (raw API response)</summary>
        <div className="mt-4 space-y-3">
          {rawSections.filter(key => result[key] !== null && result[key] !== undefined).map(key => (
            <details key={key} className="rounded-lg border border-slate-600 bg-slate-900 p-3">
              <summary className="cursor-pointer capitalize">{key.replace(/_/g, ' ')}</summary>
              <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap break-words text-xs text-slate-200">{JSON.stringify(result[key], null, 2)}</pre>
            </details>
          ))}
        </div>
      </details>
    </section>
  )
}
