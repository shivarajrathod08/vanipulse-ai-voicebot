import { AudioLines, CheckCircle2, Info, Loader2, RefreshCw, ShieldAlert } from 'lucide-react'
import type { BackendHealth, LanguageCode, LanguageMode, VoiceUIState } from '../types/voice'

interface HeaderProps {
  uiState: VoiceUIState
  currentLanguage: LanguageCode
  languageMode: LanguageMode
  health: BackendHealth | null
  healthError: string | null
  detailsOpen: boolean
  onToggleDetails: () => void
  onSelectLanguage: (mode: LanguageMode, lang?: LanguageCode) => void
}

function getConnectionBadge(uiState: VoiceUIState) {
  switch (uiState) {
    case 'connecting':
      return {
        label: 'Connecting',
        dotClass: 'bg-amber-500',
        pillClass: 'bg-amber-50 text-amber-900 border-amber-200',
        icon: <Loader2 className="w-3.5 h-3.5 animate-spin text-amber-600" aria-hidden="true" />,
      }
    case 'reconnecting':
      return {
        label: 'Reconnecting',
        dotClass: 'bg-amber-500',
        pillClass: 'bg-amber-50 text-amber-900 border-amber-200',
        icon: <RefreshCw className="w-3.5 h-3.5 animate-spin text-amber-600" aria-hidden="true" />,
      }
    case 'connection_error':
    case 'mic_permission_denied':
      return {
        label: 'Attention Needed',
        dotClass: 'bg-rose-600',
        pillClass: 'bg-rose-50 text-rose-900 border-rose-200',
        icon: <ShieldAlert className="w-3.5 h-3.5 text-rose-600" aria-hidden="true" />,
      }
    case 'connected':
    case 'listening':
    case 'user_speaking':
    case 'processing':
    case 'speaking':
    case 'language_switching':
    case 'no_speech_detected':
      return {
        label: 'Connected',
        dotClass: 'bg-emerald-600',
        pillClass: 'bg-emerald-50 text-emerald-900 border-emerald-200',
        icon: <span className="w-2 h-2 rounded-full bg-emerald-600 animate-pulse" aria-hidden="true" />,
      }
    case 'ended':
      return {
        label: 'Session Ended',
        dotClass: 'bg-slate-400',
        pillClass: 'bg-slate-100 text-slate-700 border-slate-200',
        icon: <span className="w-2 h-2 rounded-full bg-slate-500" aria-hidden="true" />,
      }
    default:
      return {
        label: 'Ready',
        dotClass: 'bg-slate-400',
        pillClass: 'bg-slate-100 text-slate-700 border-slate-200',
        icon: <span className="w-2 h-2 rounded-full bg-slate-500" aria-hidden="true" />,
      }
  }
}

export function Header({
  uiState,
  currentLanguage,
  languageMode,
  health,
  healthError,
  detailsOpen,
  onToggleDetails,
  onSelectLanguage,
}: HeaderProps) {
  const badge = getConnectionBadge(uiState)
  const systemReady = Boolean(health && health.livekit_configured && health.voice_providers_configured)

  return (
    <header className="sticky top-0 z-40 w-full bg-white/95 backdrop-blur-md border-b border-slate-200/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
        {/* Brand Identity */}
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-9 h-9 rounded-xl bg-[#4338CA] text-white flex items-center justify-center shadow-xs shrink-0">
            <AudioLines className="w-5 h-5" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-headline font-bold text-base tracking-tight text-slate-900 truncate">
                VaniPulse AI
              </span>
              <span className="hidden sm:inline-flex text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-100">
                Presale
              </span>
            </div>
            <p className="text-xs text-slate-500 truncate hidden sm:block">
              Multilingual LiveKit Voice Assistant
            </p>
          </div>
        </div>

        {/* Status, Language Control, System Health, Session Details Toggle */}
        <div className="flex items-center gap-2 sm:gap-3 shrink-0">
          {/* Connection Status */}
          <div
            role="status"
            aria-live="polite"
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full border text-xs font-medium ${badge.pillClass}`}
          >
            {badge.icon}
            <span className="hidden xs:inline sm:inline">{badge.label}</span>
          </div>

          {/* Language Switcher */}
          <div
            role="group"
            aria-label="Conversation language control"
            className="inline-flex items-center p-0.5 rounded-xl bg-slate-100 border border-slate-200/80"
          >
            <button
              type="button"
              onClick={() => onSelectLanguage('en', 'en')}
              aria-pressed={currentLanguage === 'en' && languageMode === 'en'}
              className={`min-h-[36px] px-2.5 py-1 rounded-lg text-xs font-semibold transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
                currentLanguage === 'en'
                  ? 'bg-white text-[#4338CA] shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              English
            </button>
            <button
              type="button"
              onClick={() => onSelectLanguage('hi', 'hi')}
              aria-pressed={currentLanguage === 'hi' && languageMode === 'hi'}
              className={`min-h-[36px] px-2.5 py-1 rounded-lg text-xs font-semibold transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
                currentLanguage === 'hi'
                  ? 'bg-white text-[#4338CA] shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              हिन्दी
            </button>
            <button
              type="button"
              onClick={() => onSelectLanguage('auto')}
              aria-pressed={languageMode === 'auto'}
              title="Automatically detect English or Hindi mid-conversation"
              className={`hidden md:inline-flex min-h-[36px] px-2 py-1 rounded-lg text-[11px] font-semibold uppercase tracking-wide transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
                languageMode === 'auto'
                  ? 'text-emerald-700 bg-emerald-50'
                  : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              Auto
            </button>
          </div>

          {/* System Readiness Indicator */}
          <div
            className="hidden lg:inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full bg-slate-100 border border-slate-200/70 text-xs font-medium text-slate-700"
            title={
              healthError
                ? healthError
                : systemReady
                  ? 'Backend, LiveKit, and voice providers ready'
                  : 'Backend online; configure LiveKit and voice provider keys in .env'
            }
          >
            {healthError ? (
              <>
                <ShieldAlert className="w-3.5 h-3.5 text-rose-600" aria-hidden="true" />
                <span>API Offline</span>
              </>
            ) : systemReady ? (
              <>
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" aria-hidden="true" />
                <span>Agent Ready</span>
              </>
            ) : (
              <>
                <span className="w-2 h-2 rounded-full bg-amber-500" aria-hidden="true" />
                <span>Config Pending</span>
              </>
            )}
          </div>

          {/* Collapsible Session Details Toggle */}
          <button
            type="button"
            onClick={onToggleDetails}
            aria-expanded={detailsOpen}
            aria-controls="session-details-panel"
            className={`min-h-[40px] inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-semibold transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
              detailsOpen
                ? 'bg-indigo-50 border-indigo-200 text-[#4338CA]'
                : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            <Info className="w-4 h-4" aria-hidden="true" />
            <span className="hidden sm:inline">Session Details</span>
          </button>
        </div>
      </div>
    </header>
  )
}
