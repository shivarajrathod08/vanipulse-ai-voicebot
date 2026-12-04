# Test Conversation Transcripts

This directory contains **15 documented conversation test transcripts** across the three required business scenarios:

- [Presales Transcripts (5 scenarios: PRE-01 to PRE-05)](presales_transcripts.md)
- [Sales Transcripts (5 scenarios: SAL-01 to SAL-05)](sales_transcripts.md)
- [Marketing Transcripts (5 scenarios: MKT-01 to MKT-05)](marketing_transcripts.md)

## Execution Mode Notice

- **Automated Backend Pipeline Checks**: Language detection (`BilingualLanguageDetector`), entity extraction (`ConversationManager`), scenario prompt loading, and server-side scope redirection (`ScopeValidator` + `PresaleVoiceAgent` hooks) are verified programmatically via `pytest` (`tests/`).
- **Documented End-to-End Voice Transcripts**: Because external LiveKit Cloud, Deepgram/Sarvam STT, OpenAI LLM, and TTS API credentials are not supplied in this repository environment, full live microphone-to-speaker audio conversations are documented here as **reference validation transcripts** rather than claims of live audio execution.
