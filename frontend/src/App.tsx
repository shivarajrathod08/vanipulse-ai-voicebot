import { useState } from 'react'
import { Header } from './components/Header'
import { LiveTranscript } from './components/LiveTranscript'
import { SessionDetailsDrawer } from './components/SessionDetailsDrawer'
import { VoiceStage } from './components/VoiceStage'
import { useVoiceAgent } from './hooks/useVoiceAgent'

export function App() {
  const [detailsOpen, setDetailsOpen] = useState(false)
  const {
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
    clearError,
  } = useVoiceAgent()

  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] text-[#0F172A]">
      <Header
        uiState={uiState}
        currentLanguage={currentLanguage}
        languageMode={languageMode}
        health={health}
        healthError={healthError}
        detailsOpen={detailsOpen}
        onToggleDetails={() => setDetailsOpen((prev) => !prev)}
        onSelectLanguage={(mode, lang) => {
          void switchLanguage(mode, lang)
        }}
      />

      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-7">
            <VoiceStage
              uiState={uiState}
              currentLanguage={currentLanguage}
              languageMode={languageMode}
              isMuted={isMuted}
              durationSeconds={durationSeconds}
              languageSwitches={sessionDetails?.language_switches ?? 0}
              audioBands={audioBands}
              errorBanner={errorBanner}
              noticeMessage={noticeMessage}
              onStart={() => {
                void startConversation()
              }}
              onEnd={() => {
                void endConversation()
              }}
              onToggleMute={() => {
                void toggleMute()
              }}
              onInterrupt={() => {
                void interruptAgent()
              }}
              onDismissError={clearError}
            />
          </div>

          <div className="lg:col-span-5">
            <LiveTranscript transcripts={transcripts} uiState={uiState} />
          </div>
        </div>

        <SessionDetailsDrawer
          open={detailsOpen}
          details={sessionDetails}
          onClose={() => setDetailsOpen(false)}
        />
      </main>

      {/* Hidden container for LiveKit remote audio playback elements */}
      <div ref={audioContainerRef} className="sr-only" aria-hidden="true" />
    </div>
  )
}

export default App
