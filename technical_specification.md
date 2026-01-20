# Novitas: Technical Overview

> **Proactive Health Engine — Architecture & Build Plan**

---

## Vision

Novitas reimagines healthcare interaction. Instead of users searching for information, **healthcare finds them**.

- **Personalized intelligence** surfaced before users ask
- **Natural conversation** as the primary interface
- **Automated action** that removes friction from healthcare tasks

---

## Platform Architecture

![Platform Architecture](diagrams/platform_architecture.png)

---

## User Journey: Chat as Top of Funnel

![User Journey Flow](diagrams/user_journey.png)

---

## Client Strategy

| Platform | Technology | Distribution |
|----------|------------|--------------|
| **iOS** | React Native | App Store ✅ |
| **Android** | React Native | Play Store ✅ |
| **Web** | Next.js | Browser (desktop/mobile web) |

> **Note**: PWAs cannot be published to iOS App Store. React Native provides true native apps for both stores from a shared codebase.

---

## Data Integration Plan

### Data Sources & APIs

| Data Type | Source | Format/API | Priority |
|-----------|--------|------------|----------|
| **Provider Directory** | CMS NPI Registry | REST API (free, public) | P0 |
| **User Profile** | User input + onboarding | Internal DB | P0 |
| **Insurance Eligibility** | Payer APIs / Change Healthcare | X12 270/271 EDI | P1 |
| **Claims History** | User upload / Payer portal scrape | EOB PDF → parsed | P1 |
| **Health Records** | Apple Health / FHIR | HealthKit SDK, FHIR R4 | P2 |
| **Prescription Data** | Surescripts / pharmacy APIs | NCPDP | P2 |
| **Provider Pricing** | Turquoise Health / internal | REST API | P2 |

### Data Flow

![Data Flow](diagrams/data_flow.png)

---

## Feature Roadmap

### Phase 1: Foundation (Months 1-2)
> **Goal**: Core chat experience + provider search

| Feature | Description | Priority |
|---------|-------------|----------|
| Chat Interface | Text-based conversation with agent | P0 |
| Provider Search | NPI-powered search by specialty/location | P0 |
| User Onboarding | Profile setup, insurance info capture | P0 |
| Basic Feed | Static recommendation cards | P1 |

### Phase 2: Intelligence (Months 2-4)
> **Goal**: Personalized recommendations + voice input

| Feature | Description | Priority |
|---------|-------------|----------|
| Voice Input | Speech-to-text for queries | P0 |
| Dynamic Scanners | Cost, benefits, preventive care scanning | P0 |
| Insurance Integration | Eligibility checks, in-network filtering | P1 |
| Claims Upload | Parse EOB documents | P1 |

### Phase 3: Automation (Months 4-6)
> **Goal**: Voice execution + booking

| Feature | Description | Priority |
|---------|-------------|----------|
| Voice Execution | AI calls providers to book | P0 |
| Appointment Management | View/reschedule bookings | P1 |
| Push Notifications | Proactive alerts for feed items | P1 |
| Health Records Sync | HealthKit / FHIR integration | P2 |

### Phase 4: Scale (Months 6-12)
> **Goal**: Custom models + advanced features

| Feature | Description | Priority |
|---------|-------------|----------|
| Fine-tuned Models | Healthcare-specific LLM | P0 |
| Multi-language | Spanish, other languages | P1 |
| Family Accounts | Manage dependents | P2 |
| Provider Reviews | Crowdsourced quality data | P2 |

---

## AI & Model Strategy

![Model Training Roadmap](diagrams/roadmap.png)

---

## Technology Stack

![Technology Stack](diagrams/tech_stack.png)

---

## Competitive Moats

1. **Conversational-First** — Chat is the product
2. **Data Flywheel** — Interactions improve models
3. **End-to-End** — Question → booked appointment
4. **Domain-Trained** — Healthcare-specific AI

---

## Summary

| What | How |
|------|-----|
| **Primary UX** | Chat/voice conversation |
| **Mobile** | React Native (App Store + Play Store) |
| **Web** | Next.js (browser) |
| **LLM** | Claude (Anthropic) with tool calling |
| **Voice Calls** | Vapi/Bland.ai |
| **Key Data** | NPI Registry → Insurance APIs → FHIR |
| **First Milestone** | Chat + provider search (Month 2) |
