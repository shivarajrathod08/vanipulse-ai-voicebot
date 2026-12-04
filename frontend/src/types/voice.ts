export type LanguageCode = 'en' | 'hi'
export type LanguageMode = 'auto' | 'en' | 'hi'

export type VoiceUIState =
  | 'idle'
  | 'connecting'
  | 'connected'
  | 'listening'
  | 'user_speaking'
  | 'processing'
  | 'speaking'
  | 'language_switching'
  | 'reconnecting'
  | 'connection_error'
  | 'mic_permission_denied'
  | 'no_speech_detected'
  | 'ended'

export interface TranscriptItem {
  id: string
  role: 'user' | 'assistant'
  text: string
  language: LanguageCode
  isFinal: boolean
  timestamp: string
  languageSwitched?: boolean
}

export interface LanguageHistoryEvent {
  language: LanguageCode
  timestamp: string
  trigger: string
  confidence: number
}

export interface LatencySnapshot {
  stt_ms: number | null
  llm_ms: number | null
  tts_ms: number | null
  language_detection_ms: number | null
  eou_ms: number | null
  end_to_end_ms: number | null
}

export interface SessionDetails {
  conversation_id: string
  room_name: string
  scenario: string
  current_language: LanguageCode
  language_mode: LanguageMode
  language_history: LanguageHistoryEvent[]
  user_intent: string
  entities_extracted: Record<string, string>
  conversation_start_time: string
  ended_at: string | null
  duration_seconds: number
  turn_count: number
  language_switches: number
  error_count: number
  scope_violation_count: number
  sentiment: string
  status: string
  latency_ms: LatencySnapshot
}

export interface BackendHealth {
  status: string
  service: string
  app_name: string
  app_env: string
  scenario: string
  providers: {
    stt: string
    llm: string
    tts: string
  }
  livekit_configured: boolean
  voice_providers_configured: boolean
}

export interface TokenResponse {
  token: string
  livekit_url: string
  room_name: string
  conversation_id: string
  participant_identity: string
  scenario: string
}
