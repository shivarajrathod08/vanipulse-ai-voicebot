import { useState } from 'react'
import { ArrowRight, Check, Copy, ChevronUp, Activity } from 'lucide-react'
import type { SessionDetails } from '../types/voice'

interface SessionDetailsDrawerProps {
  open: boolean
  details: SessionDetails | null
  onClose: () => void
}

function formatMs(val: number | null): string {
  return val !== null && val !== undefined ? `${Math.round(val)} ms` : '—'
}

export function SessionDetailsDrawer({ open, details, onClose }: SessionDetailsDrawerProps) {
  const [copied, setCopied] = useState(false)

  if (!open) return null

  const handleCopy = async () => {
    if (!details?.conversation_id) return
    try {
      await navigator.clipboard.writeText(details.conversation_id)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      // Ignore clipboard failure
    }
  }

  const entities = details ? Object.entries(details.entities_extracted) : []

  return (
    <section
      id="session-details-panel"
      aria-label="Session details and telemetry"
      className="bg-white rounded-3xl border border-slate-200/90 shadow-xs p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-xl bg-indigo-50 text-[#4338CA] flex items-center justify-center">
            <Activity className="w-4 h-4" aria-hidden="true" />
          </div>
          <div>
            <h3 className="font-headline font-bold text-sm text-slate-900">Session Details</h3>
            <p className="text-xs text-slate-500">
              Live conversation state, extracted entities, and measured latency
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {details?.conversation_id && (
            <button
              type="button"
              onClick={handleCopy}
              className="min-h-[36px] inline-flex items-center gap-1.5 px-3 py-1 rounded-xl bg-slate-100 hover:bg-slate-200 text-xs font-mono-code text-slate-800 transition-colors"
              title="Copy conversation ID"
            >
              <span>{details.conversation_id}</span>
              {copied ? (
                <Check className="w-3.5 h-3.5 text-emerald-600" aria-hidden="true" />
              ) : (
                <Copy className="w-3.5 h-3.5 text-slate-500" aria-hidden="true" />
              )}
            </button>
          )}
          <button
            type="button"
            onClick={onClose}
            className="min-h-[36px] inline-flex items-center gap-1 px-3 py-1 rounded-xl border border-slate-200 text-xs font-medium text-slate-600 hover:bg-slate-50"
          >
            <ChevronUp className="w-4 h-4" aria-hidden="true" />
            <span>Hide</span>
          </button>
        </div>
      </div>

      {!details ? (
        <p className="pt-4 text-xs sm:text-sm text-slate-500">
          Start a conversation to inspect live conversation ID, language history, detected intent,
          extracted entities, sentiment, and measured pipeline latency.
        </p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 pt-4">
          {/* Language History */}
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/70">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Language History
            </span>
            <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
              {details.language_history.map((item, idx) => (
                <span key={`${item.timestamp}_${idx}`} className="inline-flex items-center gap-1">
                  {idx > 0 && (
                    <ArrowRight className="w-3.5 h-3.5 text-slate-400" aria-hidden="true" />
                  )}
                  <span className="px-2 py-0.5 rounded-md bg-white border border-slate-200 text-xs font-mono-code font-bold text-[#4338CA]">
                    {item.language.toUpperCase()}
                  </span>
                </span>
              ))}
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Current: <strong className="text-slate-800">{details.current_language.toUpperCase()}</strong> · Turn count:{' '}
              <strong className="text-slate-800">{details.turn_count}</strong>
            </p>
          </div>

          {/* Intent & Sentiment */}
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/70">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Intent &amp; Sentiment
              </span>
              <span className="px-2 py-0.5 rounded-full bg-indigo-50 text-[#4338CA] text-[11px] font-semibold capitalize">
                {details.sentiment}
              </span>
            </div>
            <p className="mt-2.5 text-xs font-mono-code font-semibold text-slate-900 break-words">
              {details.user_intent}
            </p>
            <p className="mt-2 text-xs text-slate-500">
              Scope redirects: <strong className="text-slate-800">{details.scope_violation_count}</strong> · Errors:{' '}
              <strong className="text-slate-800">{details.error_count}</strong>
            </p>
          </div>

          {/* Extracted Entities */}
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/70">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Extracted Entities
            </span>
            {entities.length === 0 ? (
              <p className="mt-2.5 text-xs text-slate-500">
                No qualifying company details captured yet.
              </p>
            ) : (
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {entities.map(([key, value]) => (
                  <span
                    key={key}
                    className="px-2 py-0.5 rounded-md bg-white border border-slate-200 text-[11px] font-mono-code text-slate-800"
                  >
                    {key}: <strong>{value}</strong>
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Measured Latency */}
          <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/70">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Measured Latency
              </span>
              <span className="text-xs font-mono-code font-bold text-slate-900">
                {formatMs(details.latency_ms.end_to_end_ms)}
              </span>
            </div>
            <dl className="mt-2.5 grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] font-mono-code text-slate-600">
              <div className="flex justify-between">
                <dt>STT:</dt>
                <dd className="text-slate-900 font-semibold">{formatMs(details.latency_ms.stt_ms)}</dd>
              </div>
              <div className="flex justify-between">
                <dt>LLM:</dt>
                <dd className="text-slate-900 font-semibold">{formatMs(details.latency_ms.llm_ms)}</dd>
              </div>
              <div className="flex justify-between">
                <dt>TTS:</dt>
                <dd className="text-slate-900 font-semibold">{formatMs(details.latency_ms.tts_ms)}</dd>
              </div>
              <div className="flex justify-between">
                <dt>Lang:</dt>
                <dd className="text-slate-900 font-semibold">
                  {formatMs(details.latency_ms.language_detection_ms)}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      )}
    </section>
  )
}
