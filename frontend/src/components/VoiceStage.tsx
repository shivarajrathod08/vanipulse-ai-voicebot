import {
  AlertTriangle,
  AudioLines,
  Hand,
  Loader2,
  Mic,
  MicOff,
  PhoneCall,
  PhoneOff,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Volume2,
} from 'lucide-react'
import type { LanguageCode, LanguageMode, VoiceUIState } from '../types/voice'

interface VoiceStageProps {
  uiState: VoiceUIState
  currentLanguage: LanguageCode
  languageMode: LanguageMode
  isMuted: boolean
  durationSeconds: number
  languageSwitches: number
  audioBands: number[]
  errorBanner: string | null
  noticeMessage: string | null
  onStart: () => void
  onEnd: () => void
  onToggleMute: () => void
  onInterrupt: () => void
  onDismissError: () => void
}

function formatDuration(totalSeconds: number): string {
  const mins = Math.floor(totalSeconds / 60)
  const secs = totalSeconds % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

function getStateMeta(uiState: VoiceUIState, language: LanguageCode, isMuted: boolean) {
  if (isMuted && ['listening', 'user_speaking', 'connected'].includes(uiState)) {
    return {
      title: 'Microphone Muted',
      subtitle: 'Tap the microphone button below to resume speaking.',
      orbTone: 'bg-slate-600',
      ringTone: 'bg-slate-200/70',
      pulse: false,
      badgeTone: 'bg-slate-100 text-slate-700 border-slate-200',
    }
  }

  switch (uiState) {
    case 'connecting':
      return {
        title: 'Connecting to LiveKit Voice Room...',
        subtitle: 'Establishing encrypted WebRTC audio channel.',
        orbTone: 'bg-[#4338CA]',
        ringTone: 'bg-indigo-100',
        pulse: true,
        badgeTone: 'bg-amber-50 text-amber-900 border-amber-200',
      }
    case 'connected':
      return {
        title: 'Connected — Preparing Presale Specialist',
        subtitle: 'Your bilingual English & Hindi session is ready.',
        orbTone: 'bg-[#4338CA]',
        ringTone: 'bg-indigo-100',
        pulse: true,
        badgeTone: 'bg-emerald-50 text-emerald-900 border-emerald-200',
      }
    case 'listening':
      return {
        title:
          language === 'hi'
            ? 'Listening — हिंदी या English में बोलें'
            : 'Listening — Speak in English or Hindi',
        subtitle: 'Mid-conversation language switching is active with full memory.',
        orbTone: 'bg-[#4338CA]',
        ringTone: 'bg-indigo-100',
        pulse: true,
        badgeTone: 'bg-emerald-50 text-emerald-900 border-emerald-200',
      }
    case 'user_speaking':
      return {
        title: language === 'hi' ? 'Hearing You (हिन्दी / EN)...' : 'Hearing You...',
        subtitle: 'Streaming speech recognition active.',
        orbTone: 'bg-emerald-600',
        ringTone: 'bg-emerald-100',
        pulse: true,
        badgeTone: 'bg-emerald-50 text-emerald-900 border-emerald-200',
      }
    case 'processing':
      return {
        title: 'Thinking — Crafting Contextual Response',
        subtitle: 'Validating scenario scope & preserving conversation context.',
        orbTone: 'bg-indigo-700',
        ringTone: 'bg-amber-100',
        pulse: true,
        badgeTone: 'bg-amber-50 text-amber-900 border-amber-200',
      }
    case 'speaking':
      return {
        title:
          language === 'hi' ? 'AI Speaking · हिन्दी' : 'AI Speaking · English (IN)',
        subtitle: 'You can interrupt naturally or tap Interrupt anytime.',
        orbTone: 'bg-[#4338CA]',
        ringTone: 'bg-indigo-100',
        pulse: true,
        badgeTone: 'bg-indigo-50 text-indigo-900 border-indigo-200',
      }
    case 'language_switching':
      return {
        title:
          language === 'hi'
            ? 'Switched to हिन्दी · Context Preserved'
            : 'Switched to English · Context Preserved',
        subtitle: 'Continuing your conversation seamlessly in the active language.',
        orbTone: 'bg-[#4338CA]',
        ringTone: 'bg-emerald-100',
        pulse: true,
        badgeTone: 'bg-emerald-50 text-emerald-900 border-emerald-200',
      }
    case 'reconnecting':
      return {
        title: "Connection interrupted. We're trying to reconnect...",
        subtitle: 'Holding your conversation state while restoring WebRTC audio.',
        orbTone: 'bg-amber-600',
        ringTone: 'bg-amber-100',
        pulse: true,
        badgeTone: 'bg-amber-50 text-amber-900 border-amber-200',
      }
    case 'no_speech_detected':
      return {
        title: "We didn't catch that — please speak closer to your mic",
        subtitle: 'Speak in English or Hindi whenever you are ready.',
        orbTone: 'bg-amber-600',
        ringTone: 'bg-amber-100',
        pulse: false,
        badgeTone: 'bg-amber-50 text-amber-900 border-amber-200',
      }
    case 'mic_permission_denied':
      return {
        title: 'Microphone Access Required',
        subtitle: 'Allow microphone permission in your browser to start talking.',
        orbTone: 'bg-rose-600',
        ringTone: 'bg-rose-100',
        pulse: false,
        badgeTone: 'bg-rose-50 text-rose-900 border-rose-200',
      }
    case 'connection_error':
      return {
        title: 'Unable to Maintain Voice Connection',
        subtitle: 'Review the guidance below and retry when ready.',
        orbTone: 'bg-rose-600',
        ringTone: 'bg-rose-100',
        pulse: false,
        badgeTone: 'bg-rose-50 text-rose-900 border-rose-200',
      }
    case 'ended':
      return {
        title: 'Conversation Ended',
        subtitle: 'Review your transcript and session details, or start a new call.',
        orbTone: 'bg-slate-700',
        ringTone: 'bg-slate-100',
        pulse: false,
        badgeTone: 'bg-slate-100 text-slate-700 border-slate-200',
      }
    default:
      return {
        title: 'Meet VaniPulse Presale Voice Agent',
        subtitle: 'Speak naturally in English or हिन्दी with real-time language switching.',
        orbTone: 'bg-[#4338CA]',
        ringTone: 'bg-indigo-100/80',
        pulse: false,
        badgeTone: 'bg-slate-100 text-slate-700 border-slate-200',
      }
  }
}

export function VoiceStage({
  uiState,
  currentLanguage,
  languageMode,
  isMuted,
  durationSeconds,
  languageSwitches,
  audioBands,
  errorBanner,
  noticeMessage,
  onStart,
  onEnd,
  onToggleMute,
  onInterrupt,
  onDismissError,
}: VoiceStageProps) {
  const meta = getStateMeta(uiState, currentLanguage, isMuted)
  const isActiveCall = [
    'connecting',
    'connected',
    'listening',
    'user_speaking',
    'processing',
    'speaking',
    'language_switching',
    'reconnecting',
    'no_speech_detected',
  ].includes(uiState)

  return (
    <section
      aria-label="Primary voice interaction stage"
      className="bg-white rounded-3xl border border-slate-200/90 shadow-xs p-5 sm:p-8 flex flex-col justify-between gap-6"
    >
      {/* Top Scenario Context Row */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-50 border border-slate-200/80 text-xs font-semibold text-slate-800">
          <Sparkles className="w-3.5 h-3.5 text-[#4338CA]" aria-hidden="true" />
          <span>Enterprise Presale Specialist</span>
          <span className="px-1.5 py-0.5 rounded bg-indigo-50 text-[#4338CA] font-mono-code text-[10px]">
            EN / HI
          </span>
        </div>

        <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-50 border border-slate-200/80 text-[11px] font-mono-code text-slate-600">
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              isActiveCall ? 'bg-emerald-600' : 'bg-slate-400'
            }`}
            aria-hidden="true"
          />
          <span>
            {languageMode === 'auto'
              ? 'Auto-detect EN/HI'
              : `Locked: ${currentLanguage.toUpperCase()}`}
          </span>
        </div>
      </div>

      {/* Human-Readable Error or Recovery Banner */}
      {(errorBanner || uiState === 'mic_permission_denied') && (
        <div
          role="alert"
          className="rounded-2xl bg-rose-50 border border-rose-200 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
        >
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-xl bg-rose-600 text-white flex items-center justify-center shrink-0">
              {uiState === 'mic_permission_denied' ? (
                <MicOff className="w-4 h-4" aria-hidden="true" />
              ) : (
                <ShieldAlert className="w-4 h-4" aria-hidden="true" />
              )}
            </div>
            <div>
              <p className="text-sm font-semibold text-rose-950">
                {uiState === 'mic_permission_denied'
                  ? 'Microphone Permission Needed'
                  : 'Connection Notice'}
              </p>
              <p className="text-xs sm:text-sm text-rose-800 mt-0.5 leading-relaxed">
                {errorBanner ||
                  'Microphone access is required to start the voice conversation. Please allow microphone access and try again.'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={onStart}
              className="min-h-[40px] px-3.5 py-2 rounded-xl bg-rose-600 text-white text-xs font-semibold hover:bg-rose-700 transition-colors inline-flex items-center gap-1.5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-600"
            >
              <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
              <span>
                {uiState === 'mic_permission_denied'
                  ? 'Retry Microphone Access'
                  : 'Retry Connection'}
              </span>
            </button>
            {uiState !== 'mic_permission_denied' && (
              <button
                type="button"
                onClick={onDismissError}
                className="min-h-[40px] px-3 py-2 rounded-xl border border-rose-200 text-rose-800 text-xs font-medium hover:bg-rose-100/70 transition-colors"
              >
                Dismiss
              </button>
            )}
          </div>
        </div>
      )}

      {/* Subtle Live Notice (Language Switch / No Speech / Reconnecting) */}
      {noticeMessage && !errorBanner && (
        <div
          role="status"
          aria-live="polite"
          className="rounded-xl bg-amber-50/90 border border-amber-200 px-4 py-2.5 flex items-center justify-center gap-2 text-xs font-medium text-amber-950 text-center"
        >
          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" aria-hidden="true" />
          <span>{noticeMessage}</span>
        </div>
      )}

      {/* Central Voice Orb + Real-Time Waveform */}
      <div className="py-4 sm:py-6 flex flex-col items-center text-center">
        <div className="relative w-44 h-44 sm:w-52 sm:h-52 flex items-center justify-center">
          <div
            className={`absolute inset-2 rounded-full ${meta.ringTone} ${
              meta.pulse ? 'animate-orb-breathe' : ''
            } transition-colors duration-300`}
            aria-hidden="true"
          />
          <div
            className={`relative w-32 h-32 sm:w-36 sm:h-36 rounded-full ${meta.orbTone} text-white shadow-lg flex flex-col items-center justify-center transition-all duration-300`}
          >
            {uiState === 'connecting' || uiState === 'reconnecting' ? (
              <Loader2 className="w-10 h-10 animate-spin" aria-hidden="true" />
            ) : uiState === 'speaking' ? (
              <Volume2 className="w-10 h-10" aria-hidden="true" />
            ) : isMuted ? (
              <MicOff className="w-10 h-10" aria-hidden="true" />
            ) : uiState === 'idle' || uiState === 'ended' ? (
              <Mic className="w-10 h-10" aria-hidden="true" />
            ) : (
              <AudioLines className="w-10 h-10" aria-hidden="true" />
            )}
            <span className="mt-1.5 text-[10px] font-mono-code uppercase tracking-wider text-white/90">
              {isActiveCall ? 'LiveKit WebRTC' : 'Voice Ready'}
            </span>
          </div>
        </div>

        {/* Real-Time Audio Waveform Bars */}
        <div
          aria-hidden="true"
          className="mt-4 flex items-center justify-center gap-1.5 h-10 px-4"
        >
          {audioBands.map((amp, index) => {
            const activeHeight =
              uiState === 'speaking' || uiState === 'user_speaking'
                ? Math.max(18, Math.round(amp * 100))
                : isActiveCall && !isMuted
                  ? Math.max(14, Math.round(amp * 45))
                  : 12
            return (
              <span
                key={index}
                style={{ height: `${activeHeight}%` }}
                className={`w-1.5 rounded-full transition-all duration-100 ${
                  uiState === 'user_speaking'
                    ? 'bg-emerald-600'
                    : uiState === 'speaking'
                      ? 'bg-[#4338CA]'
                      : isActiveCall
                        ? 'bg-indigo-300'
                        : 'bg-slate-200'
                }`}
              />
            )
          })}
        </div>

        {/* Clear Status Label */}
        <div className="mt-4 flex flex-col items-center gap-1.5">
          <div
            role="status"
            aria-live="polite"
            className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border text-xs sm:text-sm font-semibold ${meta.badgeTone}`}
          >
            <span className="font-headline">{meta.title}</span>
          </div>
          <p className="text-xs sm:text-sm text-slate-600 max-w-md leading-relaxed mt-1">
            {meta.subtitle}
          </p>
        </div>

        {/* Primary Action Controls */}
        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          {!isActiveCall ? (
            <button
              type="button"
              onClick={onStart}
              className="min-h-[48px] px-7 py-3 rounded-2xl bg-[#4338CA] hover:bg-indigo-800 active:scale-[0.99] text-white font-headline font-semibold text-sm shadow-sm inline-flex items-center gap-2.5 transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
            >
              <PhoneCall className="w-4 h-4" aria-hidden="true" />
              <span>
                {uiState === 'ended' ? 'Start New Conversation' : 'Start Conversation'}
              </span>
            </button>
          ) : (
            <>
              <button
                type="button"
                onClick={onToggleMute}
                aria-pressed={isMuted}
                aria-label={isMuted ? 'Unmute microphone' : 'Mute microphone'}
                className={`min-h-[48px] min-w-[48px] px-4 py-2.5 rounded-2xl border font-semibold text-xs sm:text-sm inline-flex items-center justify-center gap-2 transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 ${
                  isMuted
                    ? 'bg-rose-50 border-rose-200 text-rose-800 hover:bg-rose-100'
                    : 'bg-white border-slate-200 text-slate-800 hover:bg-slate-50'
                }`}
              >
                {isMuted ? (
                  <MicOff className="w-4 h-4" aria-hidden="true" />
                ) : (
                  <Mic className="w-4 h-4" aria-hidden="true" />
                )}
                <span>{isMuted ? 'Unmute' : 'Mute'}</span>
              </button>

              {uiState === 'speaking' && (
                <button
                  type="button"
                  onClick={onInterrupt}
                  className="min-h-[48px] px-4 py-2.5 rounded-2xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs sm:text-sm font-semibold inline-flex items-center gap-2 transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
                >
                  <Hand className="w-4 h-4" aria-hidden="true" />
                  <span>Interrupt</span>
                </button>
              )}

              <button
                type="button"
                onClick={onEnd}
                className="min-h-[48px] px-5 py-2.5 rounded-2xl bg-rose-600 hover:bg-rose-700 text-white font-headline font-semibold text-xs sm:text-sm shadow-xs inline-flex items-center gap-2 transition-all focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-600"
              >
                <PhoneOff className="w-4 h-4" aria-hidden="true" />
                <span>End Conversation</span>
              </button>
            </>
          )}
        </div>
      </div>

      {/* Lightweight Conversation Info Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-4 border-t border-slate-100">
        <div className="p-3 rounded-2xl bg-slate-50 border border-slate-200/60">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Duration
          </span>
          <span className="mt-0.5 block text-sm font-bold font-mono-code text-slate-900">
            {formatDuration(durationSeconds)}
          </span>
        </div>

        <div className="p-3 rounded-2xl bg-slate-50 border border-slate-200/60">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Language
          </span>
          <span className="mt-0.5 inline-flex items-center gap-1.5 text-sm font-bold text-slate-900">
            <span>{currentLanguage === 'hi' ? 'हिन्दी' : 'English'}</span>
            <span className="px-1.5 py-0.5 rounded bg-indigo-50 text-[#4338CA] text-[10px] font-mono-code">
              {currentLanguage.toUpperCase()}
            </span>
          </span>
        </div>

        <div className="p-3 rounded-2xl bg-slate-50 border border-slate-200/60">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Switches
          </span>
          <span className="mt-0.5 block text-sm font-bold text-slate-900">
            {languageSwitches} {languageSwitches === 1 ? 'switch' : 'switches'}
          </span>
        </div>

        <div className="p-3 rounded-2xl bg-slate-50 border border-slate-200/60">
          <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-500">
            Status
          </span>
          <span className="mt-0.5 block text-sm font-bold text-slate-900 capitalize truncate">
            {uiState.replace(/_/g, ' ')}
          </span>
        </div>
      </div>
    </section>
  )
}
