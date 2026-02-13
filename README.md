# Agentic Clinical Workflow for Prior Authorization

## Project Overview

An autonomous AI agent system that orchestrates end-to-end clinical decision workflows for prior authorization determinations. The agent autonomously processes medical necessity requests for imaging procedures, dynamically retrieves and interprets clinical policy guidelines, and generates evidence-based approve/deny decisions with full clinical rationale—mimicking the workflow of clinical review specialists.

## Architecture & Implementation

### Agentic Workflow Architecture

The agent autonomously orchestrates the following clinical workflow steps:

1. ✅ **Clinical Data Intake** - Parses unstructured prior authorization requests and extracts clinical indicators
2. ✅ **Autonomous Decision Engine** - Evaluates medical necessity using multi-step reasoning with approve/deny/more-info classifications
3. ✅ **Dynamic Policy Retrieval** - Agent-driven RAG system using MCP (PageIndex) to query relevant clinical guidelines on-demand
4. ✅ **Criteria Evaluation** - Systematic matching of clinical evidence against policy requirements
5. ✅ **Evidence-Based Reporting** - Generates comprehensive rationale with policy citations and clinical justification
6. ✅ **Performance Validation** - Self-monitoring accuracy metrics across approval/denial pathways

### Agentic System Design

**Multi-Agent LLM Orchestration:**
- Evaluated 5+ language models (4 open-source, 2 closed-source) with agentic reasoning capabilities
- Selected top 3 performers based on multi-step clinical reasoning and policy interpretation accuracy
- Agent autonomously selects optimal model based on case complexity

**Autonomous Policy Navigation:**
- **Approach:** MCP-based agentic RAG using PageIndex for dynamic document retrieval
- **Workflow:** Agent determines which policy sections to query based on CPT codes and clinical context
- **Alternative approaches evaluated:**
  - Static API-based PDF-to-JSON transcription (rejected: lacks dynamic retrieval)
  - Rule-based keyword matching (rejected: insufficient for nuanced clinical reasoning)
- **Rationale:** Agentic RAG enables context-aware policy navigation, mirroring human clinical reviewer workflow

## Project Structure

```
prior-auth-ai-assessment/
├── README.md                          # This file
├── policies/                          # Clinical guidelines PDFs
│   ├── MSK_Imaging_Guidelines.pdf
│   └── Spine_Imaging_Guidelines.pdf
├── test-cases/                        # Prior auth requests with ground truth
├── Dataset/
│   └── raw_data_analysis/
│       ├── cpt-code-reference.csv
│       └── cpt-code-reference.json
└── [implementation files]
```

## Agentic Workflow Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 1: Clinical Data Intake                                  │
│  • Parse unstructured auth request                              │
│  • Extract CPT codes, ICD-10 codes, clinical narrative          │
└────────────────────────┬────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 2: Autonomous Policy Retrieval                           │
│  • Agent identifies relevant policy domain (MSK vs Spine)       │
│  • MCP agent queries PageIndex RAG for applicable sections      │
│  • Retrieves criteria chunks based on procedure + indications   │
└────────────────────────┬────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 3: Clinical Reasoning & Criteria Matching                │
│  • Agent evaluates clinical evidence against policy criteria    │
│  • Multi-step reasoning: symptom analysis → duration checks     │
│  • Conservative treatment verification → imaging appropriateness│
└────────────────────────┬────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 4: Decision Generation                                   │
│  • Agent synthesizes approve/deny/more-info decision            │
│  • Generates clinical rationale with policy citations           │
│  • Documents met/unmet criteria with evidence mapping           │
└────────────────────────┬────────────────────────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 5: Quality Assurance & Validation                        │
│  • Self-checks decision consistency                             │
│  • Validates policy reference accuracy                          │
│  • Generates confidence metrics for human review routing        │
└─────────────────────────────────────────────────────────────────┘
```

## Results & Performance

### Data Quality Observations
- Identified and documented inconsistencies in test cases
- Implemented validation checks for data cleanliness
- Created train/test splits to avoid overfitting

## Key Design Decisions: Agentic Approach

### 1. Agentic RAG vs. Static Knowledge Retrieval
**Decision:** Dynamic, agent-orchestrated RAG using MCP
**Rationale:** 
- Agent autonomously determines which policy sections to query based on clinical context
- Enables multi-hop reasoning across policy documents (e.g., cross-referencing MSK + Spine for multi-site imaging)
- Policies change frequently; agentic retrieval adapts without retraining
- Superior explainability through explicit policy navigation traces

### 2. Multi-Step Clinical Reasoning Workflow
**Decision:** Decomposed clinical evaluation into autonomous stages
**Rationale:**
- Mimics human clinical reviewer workflow: intake → policy lookup → criteria evaluation → decision
- Each stage can be monitored, validated, and improved independently
- Enables targeted intervention if agent gets stuck (e.g., ambiguous clinical narrative)
- Produces interpretable reasoning chains for audit compliance

### 3. MORE_INFO_NEEDED Routing Strategy
**Decision:** Treated as DENY for initial agentic workflow, routes to Human-In-The-Loop
**Rationale:**
- In production, agent escalates uncertain cases to clinical specialists
- Simplifies autonomous binary classification while maintaining safety
- Agent can flag confidence thresholds for automatic escalation
- Documented as practical guardrail for agentic system deployment

### 4. Semantic Policy Understanding vs. Keyword Matching
**Decision:** Agent uses semantic chunking with contextual understanding
**Rationale:**
- Captures clinical reasoning nuances, not just keyword presence
- Agent interprets policy intent (e.g., "conservative treatment" includes PT, NSAIDs, activity modification)
- Robust to terminology variations in clinical narratives
- Handles complex multi-criteria determinations requiring synthesis across sections

## Output Schema

The agent produces decisions in the following format:

```json
{
  "request_id": "string",
  "cpt_code": "string",
  "decision": "APPROVE | DENY | MORE_INFO_NEEDED",
  "rationale": "string - explanation of the decision",
  "criteria_met": ["array of policy criteria satisfied"],
  "criteria_not_met": ["array of policy criteria not satisfied"],
  "policy_reference": {
    "policy_name": "string",
    "section": "string"
  }
}
```

## Reference Materials

### Policy Coverage

| Policy | Procedures Covered | CPT Codes |
|--------|-------------------|-----------|
| MSK Imaging Guidelines | Knee, Hip, Ankle, Shoulder, Elbow, Pelvis MRIs | 73721-73723, 73221, 72195 |
| Spine Imaging Guidelines | Cervical, Thoracic, Lumbar Spine MRIs | 72141-72142, 72146, 72148, 72156-72158 |

### Test Case Distribution
- Total test cases: [Your count]
- APPROVE: [Count]
- DENY: [Count]
- MORE_INFO_NEEDED: [Count]

## Future Agentic Enhancements

Given additional time, the following agentic capabilities would be prioritized:

1. **Enhanced Agent Observability & Explainability**
   - Add real-time agent reasoning trace visualization
   - Implement attention mechanism tracking for policy retrieval decisions
   - Generate confidence scores at each workflow stage
   - Create "agent think-aloud" narratives for clinical transparency

2. **Multi-Agent Orchestration**
   - Deploy specialist sub-agents for different imaging modalities (MSK, Spine, Neuro)
   - Implement consensus mechanisms for edge cases (agent voting on ambiguous determinations)
   - Add critic agent for decision quality assurance before finalization

3. **Adaptive Learning Loop**
   - Agent learns from human reviewer overrides (active learning)
   - Automatic policy drift detection when guidelines are updated
   - Self-improving retrieval strategy based on accuracy feedback
   - Implement reinforcement learning for decision optimization

4. **Production-Grade Agentic Features**
   - Real-time audit logging of agent decision pathways
   - A/B testing framework for agent strategy variants
   - Automated escalation to human review based on confidence thresholds
   - Clinical decision support dashboard showing agent reasoning chains

5. **Advanced Clinical Reasoning**
   - Multi-hop reasoning across related prior authorizations (patient history)
   - Temporal reasoning for progressive conditions requiring serial imaging
   - Agent-driven clarification question generation for incomplete requests
   - Proactive identification of missing clinical information

## Development Notes

**AI Assistance Used:**
- Claude Code for implementation scaffolding
- Planning files located in: `~/.claude/plans/`
- All AI-generated code reviewed and understood

**Data Validation:**
- Identified minor inconsistencies in provided test cases
- Documented discrepancies between actual and expected outputs
- Implemented validation logic to flag anomalies

## Contact

For questions about this implementation:
- Email: yuexing@mit.edu

---

### CPT Code Reference

| CPT Code | Description | Policy |
|----------|-------------|--------|
| 73721 | MRI lower extremity joint without contrast | MSK Imaging |
| 73722 | MRI lower extremity joint with contrast | MSK Imaging |
| 73723 | MRI lower extremity joint without & with contrast | MSK Imaging |
| 73221 | MRI upper extremity joint without contrast | MSK Imaging |
| 72195 | MRI pelvis without contrast | MSK Imaging |
| 72141 | MRI cervical spine without contrast | Spine Imaging |
| 72142 | MRI cervical spine with contrast | Spine Imaging |
| 72146 | MRI thoracic spine without contrast | Spine Imaging |
| 72148 | MRI lumbar spine without contrast | Spine Imaging |
| 72156 | MRI cervical spine without & with contrast | Spine Imaging |
| 72157 | MRI thoracic spine without & with contrast | Spine Imaging |
| 72158 | MRI lumbar spine without & with contrast | Spine Imaging |

Structured reference files (for scripts/analysis): `Dataset/raw_data_analysis/cpt-code-reference.csv` and `Dataset/raw_data_analysis/cpt-code-reference.json`.

---

Good luck!
