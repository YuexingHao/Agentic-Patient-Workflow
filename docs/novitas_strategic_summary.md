# Novitas: Strategic Summary

> Autonomous Health Agent — Co-Founder Strategy Document

---

## The Problem

US healthcare is broken by **coordination failure**, not data scarcity. Patients are forced to:
- Navigate fragmented payer/provider systems alone
- Spend hours on hold for basic tasks (booking, verification, billing)
- Overpay by 3-10x due to lack of price transparency
- Miss preventive care and unused benefits worth thousands annually

**The administrative burden often exceeds the clinical one.**

---

## The Solution

**Novitas** is an AI-powered health agent that acts as a patient's personal concierge:

1. **Understands** the user through natural conversation
2. **Recommends** personalized actions (cheaper providers, unused benefits, upcoming care)
3. **Executes** tasks autonomously (books appointments, disputes bills, verifies coverage)

The agent captures intent *before* clinical encounters—enabling proactive intervention rather than reactive claims processing.

---

## Why Now

| Catalyst | Impact |
|----------|--------|
| **LLM Capability** | First time AI can handle nuanced healthcare conversations |
| **21st Century Cures Act** | Mandates patient data access via FHIR APIs |
| **Price Transparency Rules** | Payer rates now public (Turquoise Health indexed) |
| **Consumer Behavior** | Post-COVID comfort with telehealth and digital tools |

---

## Competitive Advantage

| Competitor | What They Do | Our Differentiation |
|------------|--------------|---------------------|
| **Zocdoc** | Booking only | We handle full lifecycle (find → verify → book → pay) |
| **Oscar** | Insurer with app | We work across all insurers |
| **GoodRx** | Rx pricing | We cover all healthcare spend |
| **Amazon One Medical** | Primary care chain | We're insurer/provider agnostic |

**Moat:** Proprietary "Top of Funnel" intent data provides leading indicators of healthcare utilization that payers and at-risk providers will pay premium for (via service delivery, not data sales).

---

## Business Model

| Revenue Stream | Mechanism | Timeline |
|----------------|-----------|----------|
| **Steerage Fees** | Save user $500 on MRI → take 10-20% | Phase 1 |
| **Premium Subscription** | $9.99/mo for unlimited agent actions | Phase 2 |
| **B2B SaaS** | License to self-insured employers | Phase 3 |
| **Booking Commissions** | Revenue share from provider networks | Phase 3 |

**Unit Economics (Target):**
- CAC: $30 (organic + referral heavy)
- LTV: $150+ (subscription + transaction fees)
- LTV:CAC ratio: 5:1

---

## Key Risks & Mitigations

| Risk | Severity | Mitigation |
|------|----------|------------|
| **Regulatory (FDA SaMD)** | High | Strict "administrative only" positioning—no diagnosis |
| **HIPAA Liability** | High | BAA chain with all vendors, ZDR for voice |
| **Integration Dependencies** | Medium | Multi-vendor strategy (Particle + Flexpa fallback) |
| **Consumer Trust** | Medium | Transparent AI disclosure, user controls data |
| **Execution Complexity** | Medium | Digital-first, voice fallback only |

---

## Resource Requirements

### Team (18-Month Target)
| Role | Count | Priority |
|------|-------|----------|
| Full-stack Engineers | 3 | Phase 1 |
| ML/AI Engineer | 1 | Phase 1 |
| Product Manager | 1 | Phase 1 |
| Designer | 1 | Phase 1 |
| Healthcare Ops | 1 | Phase 2 |
| Growth/Marketing | 1 | Phase 2 |

### Funding Runway
- **Seed:** $1.5-2M for 18 months
- **Burn:** ~$100K/mo (team + infra + API costs)
- **Milestone:** 10K MAU with 20% conversion to paid by end of Phase 2

---

## Success Metrics by Phase

| Phase | Timeline | Key Metrics |
|-------|----------|-------------|
| **1: Foundation** | Months 1-2 | Chat MVP live, 1K beta users |
| **2: Intelligence** | Months 2-4 | Document analysis, 5K users, first revenue |
| **3: Voice Input** | Months 4-5 | Voice queries, 15K users |
| **4: Voice Execution** | Months 5-7 | Full agent autonomy, 50K users |
| **5: Scale** | Months 7-12 | 100K+ users, B2B pilots, Series A ready |

---

## Open Questions for Co-Founders

1. **B2C vs B2B First?** Consumer app builds data flywheel, but B2B (employers) has faster revenue. Sequence?

2. **Geographic Focus?** Start in one metro with dense provider coverage, or national from day one?

3. **Voice Execution Scope?** Build full voice stack in-house, or partner with specialist (Infinitus) for B2B calls?

4. **Pricing Strategy?** Freemium with premium tier, or paid-only with trial?

---

## Appendix

For detailed technical architecture, see: [Technical Architecture Specification](./novitas_technical_architecture.md)
