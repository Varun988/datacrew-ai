type JsonObject = Record<string, unknown>

function objectValue(value: unknown): JsonObject | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
    ? value as JsonObject : null
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '(missing)'
  if (typeof value === 'number') return Number.isFinite(value)
    ? value.toLocaleString('en-US', { maximumFractionDigits: 6 }) : 'Not available'
  return String(value)
}

export default function AdvancedSQLTable({ sql, plan }: { sql: JsonObject, plan: JsonObject }) {
  const metrics = Array.isArray(plan.metrics) ? plan.metrics.map(objectValue).filter((m): m is JsonObject => m !== null) : []
  const columns = metrics.map(m => typeof m.alias === 'string' ? m.alias : '').filter(Boolean)
  const groupBy = typeof plan.group_by === 'string' ? plan.group_by : null
  const rows = Array.isArray(sql.rows) ? sql.rows.map(objectValue).filter((r): r is JsonObject => r !== null) : []
  if (!columns.length) return null
  return (
    <section className="mt-5 rounded-xl border border-slate-700 bg-slate-800 p-5" aria-label="Advanced SQL results">
      <h3 className="font-semibold">Advanced SQL results</h3>
      <p className="mt-2 text-xs text-slate-400">{rows.length} result row{rows.length === 1 ? '' : 's'} · Multiple metrics</p>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-64 text-left text-sm">
          <thead><tr className="border-b border-slate-600 text-slate-300">
            {groupBy && <th scope="col" className="px-3 py-2">{groupBy}</th>}
            {columns.map(column => <th scope="col" key={column} className="px-3 py-2 text-right">{column.replace(/_/g, ' ')}</th>)}
          </tr></thead>
          <tbody>{rows.map((row, index) => <tr key={index} className="border-b border-slate-700 last:border-0">
            {groupBy && <td className="break-words px-3 py-2">{formatValue(row.group_value)}</td>}
            {columns.map(column => <td key={column} className="px-3 py-2 text-right tabular-nums">{formatValue(row[column])}</td>)}
          </tr>)}</tbody>
        </table>
      </div>
    </section>
  )
}
