import type {
  BackendHealth,
  LanguageCode,
  LanguageMode,
  SessionDetails,
  TokenResponse,
} from '../types/voice'

function getBackendBaseUrl(): string {
  const configured = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.trim() || ''
  return configured.replace(/\/+$/, '')
}

async function parseErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const data = await response.json()
    if (typeof data?.detail?.message === 'string') return data.detail.message
    if (typeof data?.message === 'string') return data.message
    if (typeof data?.detail === 'string') return data.detail
  } catch {
    // Ignore non-JSON error body
  }
  return fallback
}

export async function fetchHealth(): Promise<BackendHealth> {
  const base = getBackendBaseUrl()
  const response = await fetch(`${base}/health`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, 'Voice backend is currently unavailable.'))
  }
  return response.json() as Promise<BackendHealth>
}

export async function requestSessionToken(
  preferredLanguage: LanguageCode,
  participantName = 'Prospect',
): Promise<TokenResponse> {
  const base = getBackendBaseUrl()
  const response = await fetch(`${base}/api/session/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({
      participant_name: participantName,
      preferred_language: preferredLanguage,
    }),
  })
  if (!response.ok) {
    throw new Error(
      await parseErrorMessage(
        response,
        'Unable to initialize a voice session right now. Please check backend connectivity.',
      ),
    )
  }
  return response.json() as Promise<TokenResponse>
}

export async function fetchSessionDetails(conversationId: string): Promise<SessionDetails> {
  const base = getBackendBaseUrl()
  const response = await fetch(`${base}/api/session/${encodeURIComponent(conversationId)}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response, 'Could not load session details.'))
  }
  return response.json() as Promise<SessionDetails>
}

export async function updateSessionLanguage(
  conversationId: string,
  language: LanguageCode,
  mode: LanguageMode,
): Promise<SessionDetails | null> {
  const base = getBackendBaseUrl()
  const response = await fetch(
    `${base}/api/session/${encodeURIComponent(conversationId)}/language`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ language, mode }),
    },
  )
  if (!response.ok) {
    return null
  }
  const data = (await response.json()) as { state?: SessionDetails }
  return data.state ?? null
}

export async function endSessionApi(conversationId: string): Promise<SessionDetails | null> {
  const base = getBackendBaseUrl()
  const response = await fetch(`${base}/api/session/${encodeURIComponent(conversationId)}/end`, {
    method: 'POST',
    headers: { Accept: 'application/json' },
  })
  if (!response.ok) {
    return null
  }
  return response.json() as Promise<SessionDetails>
}
