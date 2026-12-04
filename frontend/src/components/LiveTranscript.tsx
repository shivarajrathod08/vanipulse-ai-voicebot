import { useEffect, useRef } from 'react'
import { ArrowLeftRight, MessageSquareText } from 'lucide-react'
import type { TranscriptItem, VoiceUIState } from '../types/voice'

interface LiveTranscriptProps {
  transcripts: TranscriptItem[]
  uiState: VoiceUIState
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso)
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  } catch {
    return ''
  }
}

export function LiveTranscript({ transcripts, uiState }: LiveTranscriptProps) {
  const scrollRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [transcripts])

  return (
    <section
      aria-label="Live conversation transcript"
      className="bg-white rounded-3xl border border-slate-200/90 shadow-xs flex flex-col h-[460px] lg:h-[600px] overflow-hidden"
    >
      {/* Header */}
      <div className="px-5 py-4 border-b border-slate-100 bg-slate-50/70 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <MessageSquareText className="w-4 h-4 text-[#4338CA]" aria-hidden="true" />
          <h2 className="font-headline font-bold text-sm text-slate-900">Live Transcript</h2>
        </div>
        <span className="px-2.5 py-0.5 rounded-full bg-white border border-slate-200 text-[11px] font-mono-code font-medium text-slate-600">
          {transcripts.filter((t) => t.isFinal).length} messages
        </span>
      </div>

      {/* Transcript Messages */}
      <div
        ref={scrollRef}
        aria-live="polite"
        className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4"
      >
        {transcripts.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center px-4">
            <div className="w-11 h-11 rounded-2xl bg-indigo-50 text-[#4338CA] flex items-center justify-center mb-3">
              <MessageSquareText className="w-5 h-5" aria-hidden="true" />
            </div>
            <p className="text-sm font-semibold text-slate-800">
              Your live bilingual transcript appears here
            </p>
            <p className="text-xs text-slate-500 mt-1.5 max-w-xs leading-relaxed">
              Start a conversation and speak in English or हिन्दी. You can switch languages
              mid-conversation anytime.
            </p>
          </div>
        ) : (
          transcripts.map((item) => {
            const isUser = item.role === 'user'
            return (
              <div key={item.id} className="space-y-1.5">
                {item.languageSwitched && (
                  <div className="flex items-center justify-center py-1">
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-[11px] font-medium text-emerald-800">
                      <ArrowLeftRight className="w-3 h-3" aria-hidden="true" />
                      <span>
                        Language switched to {item.language === 'hi' ? 'हिन्दी (HI)' : 'English (EN)'}
                      </span>
                    </span>
                  </div>
                )}

                <div
                  className={`flex flex-col ${
                    isUser ? 'items-end' : 'items-start'
                  }`}
                >
                  <div className="flex items-center gap-1.5 mb-1 px-1">
                    <span
                      className={`px-2 py-0.5 rounded-md text-[10px] font-bold tracking-wide ${
                        isUser
                          ? 'bg-slate-200 text-slate-800'
                          : 'bg-[#4338CA] text-white'
                      }`}
                    >
                      {isUser ? 'USER' : 'AI'}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200/80 text-[10px] font-mono-code font-semibold text-slate-700">
                      {item.language.toUpperCase()}
                    </span>
                    <span className="text-[11px] font-mono-code text-slate-400">
                      {formatTime(item.timestamp)}
                    </span>
                    {!item.isFinal && (
                      <span className="text-[10px] italic text-indigo-600">live</span>
                    )}
                  </div>

                  <div
                    className={`max-w-[88%] px-4 py-3 rounded-2xl text-xs sm:text-sm leading-relaxed ${
                      isUser
                        ? 'bg-[#4338CA] text-white rounded-tr-sm'
                        : 'bg-slate-100 text-slate-900 rounded-tl-sm'
                    } ${!item.isFinal ? 'opacity-80' : ''}`}
                  >
                    {item.text}
                  </div>
                </div>
              </div>
            )
          })
        )}

        {uiState === 'processing' && (
          <div className="flex items-center gap-2 text-xs text-slate-500 px-1">
            <span className="w-2 h-2 rounded-full bg-[#4338CA] animate-pulse" />
            <span>AI is preparing a response...</span>
          </div>
        )}
      </div>

      {/* Footer Note */}
      <div className="px-5 py-2.5 border-t border-slate-100 bg-slate-50/70 flex items-center justify-between text-[11px] text-slate-500">
        <span>Real-time WebRTC voice transcription</span>
        <span className="font-mono-code">EN · हिन्दी</span>
      </div>
    </section>
  )
}
