import { useCallback, useEffect, useRef, useState } from 'react'
import {
  ConnectionState,
  Room,
  RoomEvent,
  Track,
  type RemoteParticipant,
  type RemoteTrack,
  type RemoteTrackPublication,
  type TranscriptionSegment,
} from 'livekit-client'
import {
  endSessionApi,
  fetchHealth,
  fetchSessionDetails,
  requestSessionToken,
  updateSessionLanguage,
} from '../services/api'
import type {
  BackendHealth,
  LanguageCode,
  LanguageMode,
  SessionDetails,
  TranscriptItem,
  VoiceUIState,
} from '../types/voice'

const TOPIC_STATE = 'vanipulse.state'
const TOPIC_TRANSCRIPT = 'vanipulse.transcript'
const TOPIC_ANALYTICS = 'vanipulse.analytics'
const TOPIC_ERROR = 'vanipulse.error'
const TOPIC_CONTROL = 'vanipulse.control'

const EMPTY_BANDS = new Array<number>(12).fill(0.08)

function normalizeLang(val: unknown, fallback: LanguageCode): LanguageCode {
  if (typeof val !== 'string') return fallback
  return val.toLowerCase().startsWith('hi') ? 'hi' : 'en'
}

export function useVoiceAgent() {
  const [uiState, setUiState] = useState<VoiceUIState>('idle')
  const [health, setHealth] = useState<BackendHealth | null>(null)
  const [healthError, setHealthError] = useState<string | null>(null)
  const [errorBanner, setErrorBanner] = useState<string | null>(null)
  const [noticeMessage, setNoticeMessage] = useState<string | null>(null)

  const [currentLanguage, setCurrentLanguage] = useState<LanguageCode>('en')
  const [languageMode, setLanguageMode] = useState<LanguageMode>('auto')
  const [isMuted, setIsMuted] = useState(false)
  const [durationSeconds, setDurationSeconds] = useState(0)
  const [transcripts, setTranscripts] = useState<TranscriptItem[]>([])
  const [sessionDetails, setSessionDetails] = useState<SessionDetails | null>(null)
  const [audioBands, setAudioBands] = useState<number[]>(EMPTY_BANDS)

  const roomRef = useRef<Room | null>(null)
  const audioContainerRef = useRef<HTMLDivElement | null>(null)
  const conversationIdRef = useRef<string | null>(null)
  const startedAtRef = useRef<number | null>(null)
  const lastLanguageRef = useRef<LanguageCode>('en')
  const analyserCleanupRef = useRef<(() => void) | null>(null)
  const switchTimerRef = useRef<number | null>(null)

  const refreshHealth = useCallback(async () => {
    try {
      const data = await fetchHealth()
      setHealth(data)
      setHealthError(null)
    } catch (err) {
      setHealthError(err instanceof Error ? err.message : 'Unable to reach backend server.')
    }
  }, [])

  useEffect(() => {
    void refreshHealth()
  }, [refreshHealth])

  // Live duration ticker while session is active
  useEffect(() => {
    const activeStates: VoiceUIState[] = [
      'connected',
      'listening',
      'user_speaking',
      'processing',
      'speaking',
      'language_switching',
      'reconnecting',
      'no_speech_detected',
    ]
    if (!activeStates.includes(uiState)) return
    if (startedAtRef.current === null) {
      startedAtRef.current = Date.now()
    }
    const interval = window.setInterval(() => {
      if (startedAtRef.current !== null) {
        setDurationSeconds(Math.floor((Date.now() - startedAtRef.current) / 1000))
      }
    }, 1000)
    return () => window.clearInterval(interval)
  }, [uiState])

  const stopAudioMonitor = useCallback(() => {
    if (analyserCleanupRef.current) {
      analyserCleanupRef.current()
      analyserCleanupRef.current = null
    }
    setAudioBands(EMPTY_BANDS)
  }, [])

  const startAudioMonitor = useCallback(
    (stream: MediaStream) => {
      stopAudioMonitor()
      try {
        const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
        const ctx = new AudioCtx()
        const source = ctx.createMediaStreamSource(stream)
        const analyser = ctx.createAnalyser()
        analyser.fftSize = 64
        analyser.smoothingTimeConstant = 0.72
        source.connect(analyser)

        const buffer = new Uint8Array(analyser.frequencyBinCount)
        let rafId = 0

        const tick = () => {
          analyser.getByteFrequencyData(buffer)
          const bands: number[] = []
          for (let i = 0; i < 12; i++) {
            const val = buffer[i + 1] ?? 0
            bands.push(Math.max(0.08, Math.min(1, val / 210)))
          }
          setAudioBands(bands)
          rafId = window.requestAnimationFrame(tick)
        }
        rafId = window.requestAnimationFrame(tick)

        analyserCleanupRef.current = () => {
          window.cancelAnimationFrame(rafId)
          source.disconnect()
          void ctx.close().catch(() => undefined)
        }
      } catch {
        // Ignore Web Audio initialization issues in restricted environments
      }
    },
    [stopAudioMonitor],
  )

  const upsertTranscript = useCallback((incoming: TranscriptItem) => {
    setTranscripts((prev) => {
      const idx = prev.findIndex((item) => item.id === incoming.id)
      const prevFinal = prev.filter((t) => t.isFinal)
      const lastFinal = prevFinal[prevFinal.length - 1]
      const switched =
        incoming.isFinal &&
        Boolean(lastFinal && lastFinal.language !== incoming.language)

      const nextItem: TranscriptItem = {
        ...incoming,
        languageSwitched: switched || incoming.languageSwitched,
      }
      if (idx >= 0) {
        const copy = [...prev]
        copy[idx] = { ...copy[idx], ...nextItem }
        return copy
      }
      return [...prev, nextItem]
    })
  }, [])

  const cleanupRoom = useCallback(async () => {
    stopAudioMonitor()
    if (audioContainerRef.current) {
      audioContainerRef.current.innerHTML = ''
    }
    if (roomRef.current) {
      try {
        await roomRef.current.disconnect()
      } catch {
        // Ignore disconnect error on teardown
      }
      roomRef.current = null
    }
  }, [stopAudioMonitor])

  useEffect(() => {
    return () => {
      if (switchTimerRef.current) window.clearTimeout(switchTimerRef.current)
      void cleanupRoom()
    }
  }, [cleanupRoom])

  const sendControlMessage = useCallback(async (payload: Record<string, unknown>) => {
    const room = roomRef.current
    if (!room || room.state !== ConnectionState.Connected) return
    const encoded = new TextEncoder().encode(JSON.stringify(payload))
    await room.localParticipant.publishData(encoded, {
      reliable: true,
      topic: TOPIC_CONTROL,
    })
  }, [])

  const startConversation = useCallback(async () => {
    setErrorBanner(null)
    setNoticeMessage(null)
    setTranscripts([])
    setSessionDetails(null)
    setDurationSeconds(0)
    startedAtRef.current = null
    setUiState('connecting')

    // 1. Verify microphone permission upfront with calm recovery UX
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setUiState('mic_permission_denied')
      setErrorBanner(
        'Your browser does not support microphone audio capture. Please use a modern browser over HTTPS or localhost.',
      )
      return
    }

    let micStream: MediaStream | null = null
    try {
      micStream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch (err) {
      const name = err instanceof DOMException ? err.name : ''
      setUiState('mic_permission_denied')
      if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        setErrorBanner(
          'No microphone was detected. Please connect a microphone and try again.',
        )
      } else {
        setErrorBanner(
          'Microphone access is required to start the voice conversation. Please allow microphone access and try again.',
        )
      }
      return
    }

    // Stop temporary probe stream before LiveKit opens its managed audio track
    micStream.getTracks().forEach((t) => t.stop())

    try {
      const tokenData = await requestSessionToken(currentLanguage)
      conversationIdRef.current = tokenData.conversation_id

      const livekitUrl =
        tokenData.livekit_url ||
        ((import.meta.env.VITE_LIVEKIT_URL as string | undefined)?.trim() || '')

      if (!livekitUrl) {
        throw new Error(
          'LiveKit server URL is not configured. Please verify server settings.',
        )
      }

      const room = new Room({
        adaptiveStream: true,
        dynacast: true,
      })
      roomRef.current = room

      room.on(RoomEvent.Reconnecting, () => {
        setUiState('reconnecting')
        setNoticeMessage("Connection interrupted. We're trying to reconnect...")
      })

      room.on(RoomEvent.Reconnected, () => {
        setNoticeMessage(null)
        setUiState('listening')
        void sendControlMessage({ type: 'request_state' })
      })

      room.on(RoomEvent.Disconnected, () => {
        stopAudioMonitor()
        setUiState((prev) => (prev === 'connection_error' ? prev : 'ended'))
      })

      room.on(
        RoomEvent.TrackSubscribed,
        (track: RemoteTrack, _pub: RemoteTrackPublication, _participant: RemoteParticipant) => {
          if (track.kind === Track.Kind.Audio) {
            const el = track.attach()
            el.autoplay = true
            audioContainerRef.current?.appendChild(el)
            if (track.mediaStream) {
              startAudioMonitor(track.mediaStream)
            }
          }
        },
      )

      room.on(RoomEvent.TrackUnsubscribed, (track: RemoteTrack) => {
        track.detach().forEach((el) => el.remove())
      })

      room.on(
        RoomEvent.TranscriptionReceived,
        (segments: TranscriptionSegment[], participant) => {
          if (!segments.length) return
          const isLocal = participant?.isLocal ?? false
          for (const seg of segments) {
            if (!seg.text.trim()) continue
            upsertTranscript({
              id: seg.id,
              role: isLocal ? 'user' : 'assistant',
              text: seg.text.trim(),
              language: normalizeLang(seg.language, lastLanguageRef.current),
              isFinal: seg.final,
              timestamp: new Date().toISOString(),
            })
          }
        },
      )

      room.on(RoomEvent.DataReceived, (payload: Uint8Array, _participant, _kind, topic?: string) => {
        try {
          const parsed = JSON.parse(new TextDecoder().decode(payload)) as Record<string, unknown>

          if (topic === TOPIC_STATE) {
            const nextState = String(parsed.state || 'listening') as VoiceUIState
            if (parsed.language) {
              const lang = normalizeLang(parsed.language, lastLanguageRef.current)
              lastLanguageRef.current = lang
              setCurrentLanguage(lang)
            }
            if (nextState === 'language_switching') {
              const targetLang = normalizeLang(parsed.language, lastLanguageRef.current)
              setUiState('language_switching')
              setNoticeMessage(
                targetLang === 'hi'
                  ? 'Switched to हिन्दी · Context preserved'
                  : 'Switched to English · Context preserved',
              )
              if (switchTimerRef.current) window.clearTimeout(switchTimerRef.current)
              switchTimerRef.current = window.setTimeout(() => {
                setUiState((curr) => (curr === 'language_switching' ? 'listening' : curr))
              }, 2200)
            } else if (nextState === 'no_speech_detected') {
              setUiState('no_speech_detected')
              setNoticeMessage(
                typeof parsed.message === 'string'
                  ? parsed.message
                  : "We didn't catch that — please speak closer to your microphone.",
              )
            } else {
              setNoticeMessage(null)
              setUiState(nextState)
            }
          } else if (topic === TOPIC_TRANSCRIPT) {
            const role = parsed.role === 'user' ? 'user' : 'assistant'
            const lang = normalizeLang(parsed.language, lastLanguageRef.current)
            const text = String(parsed.text || '').trim()
            if (text) {
              upsertTranscript({
                id: String(parsed.id || `${role}_${Date.now()}`),
                role,
                text,
                language: lang,
                isFinal: Boolean(parsed.is_final),
                timestamp: String(parsed.timestamp || new Date().toISOString()),
              })
            }
          } else if (topic === TOPIC_ANALYTICS) {
            const details = parsed as unknown as SessionDetails
            setSessionDetails(details)
            if (details.current_language) {
              lastLanguageRef.current = details.current_language
              setCurrentLanguage(details.current_language)
            }
            if (details.language_mode) {
              setLanguageMode(details.language_mode)
            }
          } else if (topic === TOPIC_ERROR) {
            setErrorBanner(
              typeof parsed.message === 'string'
                ? parsed.message
                : 'A brief voice processing error occurred. Please try speaking again.',
            )
          }
        } catch {
          // Ignore malformed non-JSON packets
        }
      })

      await room.connect(livekitUrl, tokenData.token)
      await room.localParticipant.setMicrophoneEnabled(true)
      setIsMuted(false)
      startedAtRef.current = Date.now()
      setUiState('connected')

      const initialDetails = await fetchSessionDetails(tokenData.conversation_id).catch(() => null)
      if (initialDetails) {
        setSessionDetails(initialDetails)
      }
    } catch (err) {
      await cleanupRoom()
      setUiState('connection_error')
      const msg = err instanceof Error ? err.message : ''
      if (msg.toLowerCase().includes('ice') || msg.toLowerCase().includes('websocket') || msg.toLowerCase().includes('failed to fetch')) {
        setErrorBanner(
          'Unable to connect to the live voice server right now. Please check your connection and try again.',
        )
      } else {
        setErrorBanner(
          msg || 'Unable to start the voice conversation. Please try again.',
        )
      }
    }
  }, [cleanupRoom, currentLanguage, sendControlMessage, startAudioMonitor, stopAudioMonitor, upsertTranscript])

  const endConversation = useCallback(async () => {
    const cid = conversationIdRef.current
    await cleanupRoom()
    setUiState('ended')
    setNoticeMessage(null)
    if (cid) {
      const finalized = await endSessionApi(cid)
      if (finalized) {
        setSessionDetails(finalized)
        setDurationSeconds(Math.round(finalized.duration_seconds))
      }
    }
  }, [cleanupRoom])

  const toggleMute = useCallback(async () => {
    const room = roomRef.current
    if (!room || room.state !== ConnectionState.Connected) return
    const nextMuted = !isMuted
    await room.localParticipant.setMicrophoneEnabled(!nextMuted)
    setIsMuted(nextMuted)
  }, [isMuted])

  const interruptAgent = useCallback(async () => {
    await sendControlMessage({ type: 'interrupt' })
    setUiState('listening')
  }, [sendControlMessage])

  const switchLanguage = useCallback(
    async (mode: LanguageMode, explicitLang?: LanguageCode) => {
      setLanguageMode(mode)
      const targetLang = explicitLang || currentLanguage
      if (mode !== 'auto') {
        lastLanguageRef.current = targetLang
        setCurrentLanguage(targetLang)
      }
      await sendControlMessage({
        type: 'set_language',
        mode,
        language: targetLang,
      })
      if (conversationIdRef.current && mode !== 'auto') {
        const updated = await updateSessionLanguage(
          conversationIdRef.current,
          targetLang,
          mode,
        )
        if (updated) setSessionDetails(updated)
      }
      if (mode !== 'auto') {
        setNoticeMessage(
          targetLang === 'hi'
            ? 'Switched to हिन्दी · Context preserved'
            : 'Switched to English · Context preserved',
        )
      } else {
        setNoticeMessage('Auto language detection enabled (English / हिन्दी)')
      }
    },
    [currentLanguage, sendControlMessage],
  )

  return {
    uiState,
    health,
    healthError,
    errorBanner,
    noticeMessage,
    currentLanguage,
    languageMode,
    isMuted,
    durationSeconds,
    transcripts,
    sessionDetails,
    audioBands,
    audioContainerRef,
    startConversation,
    endConversation,
    toggleMute,
    interruptAgent,
    switchLanguage,
    refreshHealth,
    clearError: () => setErrorBanner(null),
  }
}
