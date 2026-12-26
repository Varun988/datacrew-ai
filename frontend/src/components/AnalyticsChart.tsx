import Plot from 'react-plotly.js'
import type { Data, Layout, Config } from 'plotly.js'

type JsonObject = Record<string, unknown>

function object(value: unknown): JsonObject | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as JsonObject : null
}

function validFigure(value: unknown): { data: Data[]; layout: Partial<Layout>; config: Partial<Config> } | null {
  const figure = object(value)
  if (!figure || !Array.isArray(figure.data) || !figure.data.length ||
      !figure.data.every(item => object(item) !== null)) return null
  const layout = object(figure.layout) ?? {}
  // Only data and layout are used; ignore any arbitrary configuration in responses.
  return {
    data: figure.data as Data[],
    layout: layout as Partial<Layout>,
    config: { responsive: true, displaylogo: false, scrollZoom: false },
  }
}

export default function AnalyticsChart({ visualization }: { visualization: unknown }) {
  if (visualization === null || visualization === undefined) return null
  const chart = object(visualization)
  const figure = validFigure(chart?.plotly)
  if (!figure) {
    return <section className="mt-6 rounded-xl border border-amber-800 bg-amber-950/30 p-5 text-amber-200" role="status">
      A visualization was returned, but its Plotly figure could not be displayed. Check Technical details.
    </section>
  }
  const provenance = typeof chart?.provenance === 'string' ? chart.provenance : 'Not specified'
  const kind = typeof chart?.kind === 'string' ? chart.kind : 'chart'
  return (
    <section className="mt-6 rounded-xl border border-slate-700 bg-slate-800 p-5" aria-label="Interactive visualization">
      <h3 className="text-lg font-semibold">Interactive visualization</h3>
      <p className="mt-1 text-sm text-slate-400">{kind} · Data source: {provenance}</p>
      <div className="mt-4 overflow-hidden rounded-lg bg-white p-2">
        <Plot
          data={figure.data}
          layout={{ ...figure.layout, autosize: true, margin: { l: 55, r: 20, t: 55, b: 65 } }}
          config={figure.config}
          useResizeHandler
          style={{ width: '100%', height: '420px' }}
        />
      </div>
      <p className="mt-3 text-xs text-slate-400">Hover to inspect values. Use the chart toolbar to zoom, pan, or export an image.</p>
    </section>
  )
}
