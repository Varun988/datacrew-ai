type JsonObject = Record<string, unknown>

function asObject(value: unknown): JsonObject | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as JsonObject : null
}

function text(value: unknown): string | null {
  return typeof value === 'string' && value.trim() ? value.trim() : null
}

function listOfText(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string' && !!item.trim()) : []
}

function numberText(value: unknown): string | null {
  return typeof value === 'number' && Number.isFinite(value)
    ? value.toLocaleString('en-US', { maximumFractionDigits: 6 }) : null
}

const names: Record<string, string> = {
  mean: 'Mean', median: 'Median', std: 'Standard deviation',
  correlation: 'Correlation', outliers_iqr: 'IQR outlier count',
}

export default function StatisticsInsights({ statistics, insights }: { statistics: unknown; insights: unknown }) {
  const stat = asObject(statistics)
  const insight = asObject(insights)
  if (!stat && !insight) return null
  const operation = text(stat?.operation)
  const column = text(stat?.column)
  const second = text(stat?.second_column)
  const value = numberText(stat?.value)
  const observations = typeof stat?.observations === 'number' && Number.isFinite(stat.observations)
    ? stat.observations.toLocaleString('en-US') : null
  const summary = text(insight?.summary)
  const findings = listOfText(insight?.findings)
  const caveats = listOfText(insight?.caveats)

  return (
    <div className="mt-6 space-y-5">
      {stat && (
        <section className="rounded-xl border border-slate-700 bg-slate-800 p-5" aria-label="Statistical analysis">
          <h3 className="text-lg font-semibold">Statistical analysis</h3>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div className="rounded-lg border border-indigo-800 bg-indigo-950/40 p-4">
              <p className="text-sm text-indigo-200">{operation ? (names[operation] ?? operation) : 'Statistic'}{column ? ` · ${column}` : ''}{second ? ` vs ${second}` : ''}</p>
              <p className="mt-2 break-all text-3xl font-bold">{value ?? 'Not available'}</p>
            </div>
            <div className="rounded-lg border border-slate-600 bg-slate-900 p-4">
              <p className="text-sm text-slate-300">Observations used</p>
              <p className="mt-2 text-3xl font-bold">{observations ?? 'Not available'}</p>
            </div>
          </div>
          <p className="mt-3 text-xs text-slate-400">Computed by the backend statistical worker. For IQR outliers, the value is a count.</p>
        </section>
      )}
      {insight && (
        <section className="rounded-xl border border-slate-700 bg-slate-800 p-5" aria-label="AI generated insights">
          <h3 className="text-lg font-semibold">AI-generated insights</h3>
          <p className="mt-1 text-xs text-slate-400">Interpretation generated from structured analysis evidence, not independently verified facts.</p>
          {summary && <p className="mt-4 whitespace-pre-wrap text-slate-100">{summary}</p>}
          {findings.length > 0 && <div className="mt-4"><h4 className="font-semibold text-blue-200">Key findings</h4>
            <ul className="mt-2 list-disc space-y-2 pl-5 text-slate-200">{findings.map((item, index) => <li key={index}>{item}</li>)}</ul>
          </div>}
          {caveats.length > 0 && <div className="mt-4 rounded-lg border border-amber-800 bg-amber-950/30 p-4"><h4 className="font-semibold text-amber-200">Caveats</h4>
            <ul className="mt-2 list-disc space-y-2 pl-5 text-amber-100">{caveats.map((item, index) => <li key={index}>{item}</li>)}</ul>
          </div>}
          {!summary && findings.length === 0 && caveats.length === 0 && <p className="mt-3 text-slate-400">No structured insight text returned. Check Technical details.</p>}
        </section>
      )}
    </div>
  )
}
