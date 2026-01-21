# Novitas: Technical Architecture Specification

> Autonomous Health Agent — Digital-First Execution Platform

---

## 1. Executive Summary

Novitas is an **Autonomous Health Agent** that acts as a patient's concierge for navigating the US healthcare system. The agent captures user intent through conversational interfaces, surfaces personalized recommendations, and executes healthcare tasks on behalf of the user.

**Core Value Proposition:**
- Capture "Top of Funnel" intent data before clinical encounters
- Enable price arbitrage through real-time cost comparison
- Execute administrative tasks (booking, verification, bill disputes) autonomously

**Execution Philosophy:** Digital-First, Voice-Second
- Primary execution via API integrations and FHIR standards
- Voice calling reserved as fallback for providers without digital access
- All calls managed server-side, never on mobile devices

---

## 2. System Architecture

### 2.1 High-Level Overview

![System Architecture](diagrams/system_architecture.png)

### 2.2 Layer Responsibilities

| Layer | Components | Responsibility |
|-------|------------|----------------|
| **Client** | iOS, Android, Web apps | User interface, voice input, notifications |
| **API Gateway** | FastAPI, Auth | Request routing, authentication, rate limiting |
| **Intelligence** | Fast Brain, Slow Brain, Orchestrator | Conversation, reasoning, task planning |
| **Voice** | LiveKit, STT, TTS, Telephony | Real-time voice processing, outbound calls |
| **Execution** | Digital Executor, Voice Fallback | Task execution via APIs or phone |
| **Integration** | Particle, NexHealth, Turquoise, NPI | External healthcare data sources |
| **Data** | PostgreSQL, Weaviate, Neo4j, Redis | Storage, search, knowledge, caching |

---

## 3. Split Brain LLM Architecture

The agent uses two specialized LLMs optimized for different tasks:

### 3.1 Fast Brain (Conversational)

| Attribute | Specification |
|-----------|---------------|
| **Model** | GPT-4o-mini or Llama-3-70B (Groq) |
| **Latency Target** | < 300ms time-to-first-token |
| **Context Window** | ~8K tokens |
| **Purpose** | Real-time voice interaction |

**Handles:**
- Immediate conversational responses
- Filler phrases ("Let me check that...")
- Intent classification
- Simple Q&A ("What's my deductible?")

### 3.2 Slow Brain (Analytical)

| Attribute | Specification |
|-----------|---------------|
| **Model** | Claude 3.5 Sonnet |
| **Latency Target** | Asynchronous (1-10 seconds) |
| **Context Window** | 200K tokens |
| **Purpose** | Complex reasoning and analysis |

**Handles:**
- Medical document analysis (EOBs, bills)
- Clinical record interpretation
- Multi-step task planning
- Knowledge graph queries for safety validation

### 3.3 Orchestration Flow

![Split Brain LLM Flow](diagrams/split_brain_flow.png)

---

## 4. Execution Strategy

### 4.1 Execution Priority Ladder

![Execution Priority Ladder](diagrams/execution_ladder.png)

Tasks are executed in order of reliability:

| Priority | Method | Use Case | Reliability |
|----------|--------|----------|-------------|
| **P0** | Direct API Integration | Partners with API access | 99%+ |
| **P1** | FHIR/Cures Act APIs | Health records via aggregators | 95%+ |
| **P2** | Portal RPA | Screen scraping patient portals | 80% |
| **P3** | Server-Side Voice | AI calls provider | 60% |

### 4.2 Integration Partners

| Partner | Capability | Priority |
|---------|------------|----------|
| **Particle Health** | Patient records, claims history (FHIR R4) | P0 |
| **Flexpa** | Insurance eligibility, EOBs | P0 |
| **NexHealth** | Appointment booking (25K+ practices) | P1 |
| **Turquoise Health** | Price transparency data | P1 |
| **CMS NPI Registry** | Provider directory | P0 |

### 4.3 Voice Fallback Architecture

Voice is used only when digital execution is unavailable. Calls are hosted server-side:

![Voice Fallback Architecture](diagrams/voice_fallback.png)

**Key Design Decisions:**
- Calls persist even if user closes app
- Full audio quality control on server
- Compliance logging centralized
- No iOS/Android background execution limits

---

## 5. Mobile Architecture

### 5.1 Technology Stack

| Platform | Technology |
|----------|------------|
| **iOS** | React Native + Swift native modules |
| **Android** | React Native + Kotlin native modules |
| **Framework** | React Native 0.73+ |

### 5.2 Native Modules Required

| Module | Purpose |
|--------|---------|
| **CallKit Bridge** | iOS VoIP status display |
| **ConnectionService Bridge** | Android call management |
| **Audio Session Manager** | Handle interruptions |
| **Push Handler** | Wake app for task updates |

### 5.3 Mobile App Scope

**The App Handles:**
- Conversational UI (chat/voice input)
- Displaying recommendations and cards
- User authentication and profile
- Push notifications for task updates
- Reviewing and approving agent actions

**The App Does NOT Handle:**
- Long-running background calls
- Direct provider phone calls
- Audio processing for voice AI

---

## 6. Voice Infrastructure

### 6.1 Technology Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| **Transport** | LiveKit | Low-latency WebRTC, used by OpenAI |
| **STT** | Deepgram Nova-2 | ~200ms latency, medical vocabulary |
| **TTS** | Cartesia Sonic | <100ms first byte latency |
| **Telephony** | Twilio Programmable Voice | PSTN connectivity |
| **Orchestration** | Custom Go/Rust server | Full control, <50ms routing |

### 6.2 Latency Budget

Human conversational threshold: 200-500ms. Target end-to-end latency:

| Stage | Target |
|-------|--------|
| Audio capture → STT | 200ms |
| STT → Fast Brain | 50ms |
| Fast Brain inference | 300ms |
| Response → TTS | 100ms |
| **Total** | **650ms** |

---

## 7. Data Strategy

### 7.1 Data Storage

| Data Type | Storage | Purpose |
|-----------|---------|---------|
| User profiles | PostgreSQL | Core user data |
| Intent signals | Weaviate | Semantic search + steerage |
| Clinical knowledge | Neo4j | Drug interactions, safety |
| Session state | Redis | Real-time caching |

### 7.2 Consent Framework

| Data Type | Consent Required | Retention |
|-----------|------------------|-----------|
| Profile Data | Terms of Service | Indefinite |
| Conversation Logs | Explicit opt-in | 90 days |
| Health Records | HIPAA authorization | User-controlled |
| Intent Signals | Explicit opt-in | Anonymized |

### 7.3 Zero Data Retention for Voice

All voice vendors must support ZDR:
- No audio stored after transcription
- No transcript stored after session
- Audit logs only (timestamps, not content)

---

## 8. Regulatory Compliance

### 8.1 AI Transparency

| Regulation | Requirement | Implementation |
|------------|-------------|----------------|
| **TCPA/FCC** | Disclose AI on outbound calls | Immediate announcement |
| **CA B&P 17940** | Bot disclosure | Start of every conversation |
| **HIPAA** | BAAs with data handlers | Full BAA chain |

### 8.2 Administrative vs. Diagnostic Boundary

The agent operates in **administrative** capacity only:

| Diagnostic (Prohibited) | Administrative (Allowed) |
|-------------------------|--------------------------|
| "It sounds like a meniscus issue" | "You might want to see an orthopedist" |
| "You should get an MRI" | "An orthopedist can determine if imaging is needed" |
| "This interaction is dangerous" | "I found a potential interaction—please discuss with your doctor" |

---

## 9. Technology Stack Summary

| Layer | Technology |
|-------|------------|
| **Mobile** | React Native + Native Modules |
| **Web** | Next.js 14 |
| **API** | FastAPI (Python) |
| **Voice Transport** | LiveKit |
| **STT** | Deepgram Nova-2 |
| **TTS** | Cartesia Sonic |
| **Fast LLM** | GPT-4o-mini or Groq/Llama-3 |
| **Slow LLM** | Claude 3.5 Sonnet |
| **User DB** | PostgreSQL |
| **Vector DB** | Weaviate |
| **Knowledge Graph** | Neo4j |
| **Cache/Queue** | Redis |

---

## 10. Implementation Roadmap

### Phase 1: Foundation (Months 1-2)
- Chat interface with Fast Brain
- Provider search via NPI Registry
- Particle Health integration for records
- Basic recommendation engine
- User onboarding flow

### Phase 2: Intelligence (Months 2-4)
- Claude integration for document analysis
- NexHealth integration for booking
- Turquoise Health for pricing
- Weaviate for intent storage
- Neo4j knowledge graph

### Phase 3: Voice Input (Months 4-5)
- LiveKit voice input streaming
- Deepgram real-time transcription
- Voice-to-text in mobile app
- Hands-free query mode

### Phase 4: Voice Execution (Months 5-7)
- Twilio telephony integration
- IVR navigation engine
- Server-side call orchestrator
- Push notifications for status
- User approval workflows

### Phase 5: Scale (Months 7-12)
- Fine-tuned medical STT
- Provider digitization scoring
- B2B employer portal
- Multi-language support

---

## 11. Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| **Voice Fallback** | Build in-house | Full compliance control |
| **LLM Strategy** | Multi-vendor (OpenAI + Anthropic) | Each optimized for its task |
| **Integration Priority** | Particle → NexHealth → Turquoise | Data first, booking, then pricing |
| **Voice Stack** | Custom (LiveKit + Deepgram + Cartesia) | Maximum control and quality |
