import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import ResultsDashboard from './ResultsDashboard'
import type { AnalysisResponse } from '../services/analyticsApi'

// The chart library is intentionally not imported for these unit tests.
vi.mock('./AnalyticsChart', () => ({
  default: () => <div data-testid="mock-chart">Chart loaded</div>,
}))

function response(overrides: Partial<AnalysisResponse> = {}): AnalysisResponse {
  return { question: 'Analyze sales', trace: ['supervisor'], ...overrides }
}

describe('ResultsDashboard', () => {
  it('shows a scalar SQL result and verified badge', () => {
    render(<ResultsDashboard result={response({
      sql: { operation: 'sum', column: 'revenue', group_by: null, rows: [{ result: 145000 }] },
      validation: { status: 'verified' },
      trace: ['supervisor', 'sql_analyst', 'validator'],
    })} />)
    expect(screen.getByText('145,000')).toBeInTheDocument()
    expect(screen.getByText('✓ Verified')).toBeInTheDocument()
    expect(screen.getByText(/SQL Analyst/)).toBeInTheDocument()
  })

  it('hides SQL and validation cards for statistics-only results', () => {
    render(<ResultsDashboard result={response({
      statistics: { operation: 'mean', column: 'revenue', value: 18125, observations: 8 },
      trace: ['supervisor', 'statistics'],
    })} />)
    expect(screen.getByText('18,125')).toBeInTheDocument()
    expect(screen.getByText('8')).toBeInTheDocument()
    expect(screen.queryByText('SQL result')).not.toBeInTheDocument()
    expect(screen.queryByText('Independent validation')).not.toBeInTheDocument()
  })

  it('renders grouped SQL rows as a table without inventing a total', () => {
    render(<ResultsDashboard result={response({
      sql: { operation: 'sum', column: 'revenue', group_by: 'region', rows: [
        { group_value: 'North', result: 61000 },
        { group_value: 'West', result: 60000 },
      ] },
    })} />)
    const table = screen.getByRole('table')
    expect(within(table).getByText('North')).toBeInTheDocument()
    expect(within(table).getByText('61,000')).toBeInTheDocument()
    expect(within(table).getByText('West')).toBeInTheDocument()
    expect(screen.getByText('2 result rows')).toBeInTheDocument()
    expect(screen.queryByText('121,000')).not.toBeInTheDocument()
  })

  it('does not claim verification when status is not verified', () => {
    render(<ResultsDashboard result={response({ validation: { status: 'mismatch' } })} />)
    expect(screen.getByText('mismatch')).toBeInTheDocument()
    expect(screen.queryByText('✓ Verified')).not.toBeInTheDocument()
  })

  it('displays evidence-based insight summary, findings, and caveats', () => {
    render(<ResultsDashboard result={response({
      insights: { summary: 'Revenue totals 145000.', findings: ['Revenue is 145000.'], caveats: ['Small dataset.'] },
    })} />)
    expect(screen.getByText('Revenue totals 145000.')).toBeInTheDocument()
    expect(screen.getByText('Revenue is 145000.')).toBeInTheDocument()
    expect(screen.getByText('Small dataset.')).toBeInTheDocument()
  })

  it('handles absent optional results and trace', () => {
    render(<ResultsDashboard result={response({ trace: null })} />)
    expect(screen.getByText('No execution trace returned.')).toBeInTheDocument()
    expect(screen.queryByText('SQL result')).not.toBeInTheDocument()
  })

  it('renders the chart only when a visualization is present', async () => {
    const { rerender } = render(<ResultsDashboard result={response()} />)
    expect(screen.queryByTestId('mock-chart')).not.toBeInTheDocument()
    rerender(<ResultsDashboard result={response({ visualization: { kind: 'bar', plotly: { data: [{ type: 'bar', x: ['N'], y: [10] }] } } })} />)
    expect(await screen.findByTestId('mock-chart')).toBeInTheDocument()
  })

  it('renders advanced multi-metric SQL columns and grouped values', () => {
    render(<ResultsDashboard result={response({
      plan: { tasks: ['sql_analyst'], advanced_sql: {
        metrics: [
          { operation: 'sum', column: 'revenue', alias: 'total_rev' },
          { operation: 'avg', column: 'revenue', alias: 'avg_rev' },
          { operation: 'count', column: null, alias: 'txn_count' },
        ], group_by: 'region', order_by: 'total_rev', limit: 5,
      } },
      sql: { rows: [
        { group_value: 'North', total_rev: 4000, avg_rev: 2000, txn_count: 2 },
        { group_value: 'South', total_rev: 1500, avg_rev: 1500, txn_count: 1 },
      ], row_count: 2 },
      validation: { status: 'verified' },
    })} />)
    const table = within(screen.getByRole('region', { name: 'Advanced SQL results' })).getByRole('table')
    expect(within(table).getByRole('columnheader', { name: 'region' })).toBeInTheDocument()
    expect(within(table).getByRole('columnheader', { name: 'total rev' })).toBeInTheDocument()
    expect(within(table).getByRole('columnheader', { name: 'avg rev' })).toBeInTheDocument()
    expect(within(table).getByRole('columnheader', { name: 'txn count' })).toBeInTheDocument()
    expect(within(table).getByText('North')).toBeInTheDocument()
    expect(within(table).getByText('4,000')).toBeInTheDocument()
    expect(screen.getByText('✓ Verified')).toBeInTheDocument()
  })

  it('renders advanced scalar metrics without a grouping column', () => {
    render(<ResultsDashboard result={response({
      plan: { advanced_sql: { metrics: [{ operation: 'count', column: null, alias: 'transactions' }], group_by: null } },
      sql: { rows: [{ transactions: 3 }], row_count: 1 },
    })} />)
    const table = within(screen.getByRole('region', { name: 'Advanced SQL results' })).getByRole('table')
    expect(within(table).getByRole('columnheader', { name: 'transactions' })).toBeInTheDocument()
    expect(within(table).getByText('3')).toBeInTheDocument()
  })
})
