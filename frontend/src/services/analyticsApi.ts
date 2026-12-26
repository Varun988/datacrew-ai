const API_ENDPOINT = '/api/v1/agent-analysis/unified'

export interface AnalysisResponse {
  question: string
  tasks?: string[]
  dataset_profile?: Record<string, unknown>
  discovery?: Record<string, unknown> | null
  quality?: Record<string, unknown> | null
  sql?: Record<string, unknown> | null
  statistics?: Record<string, unknown> | null
  visualization?: Record<string, unknown> | null
  validation?: Record<string, unknown> | null
  insights?: Record<string, unknown> | null
  trace?: unknown
  [key: string]: unknown
}

export async function analyzeDataset(
  file: File,
  question: string,
): Promise<AnalysisResponse> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('question', question)

  const response = await fetch(API_ENDPOINT, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    let message = `Analysis failed (HTTP ${response.status})`
    try {
      const error: unknown = await response.json()
      if (
        typeof error === 'object' &&
        error !== null &&
        'detail' in error &&
        typeof error.detail === 'string'
      ) {
        message = error.detail
      }
    } catch {
      // Keep the safe HTTP status message if the body is not JSON.
    }
    throw new Error(message)
  }

  return (await response.json()) as AnalysisResponse
}
