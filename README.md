# Prior Authorization AI Assessment

## Objective

Build an AI-powered Prior Authorization agent that automates medical necessity determinations for imaging procedures on behalf of a health insurance payer.

Your solution should:
1. [Baseline] Process prior authorization requests (test cases) 
2. Make automated approve/deny/more-info decisions and provide a supporting rationale
3. [Priority2] Reference the clinical policy guidelines (PDFs) located in ./policies
  Options: 
    I. MCP agent connect with reference files through RAG (chunking): https://github.com/VectifyAI/PageIndex; 
    II. Use external APIs to transcribe into JSON / structured data format
    III. select keywords from ./test folder to find matches in the policies
4. Identify which policy criteria were met or not met
5. [Priority1] Measure & report your solution's overall accuracy, and the true approvals + true denials accuracy.
6. Include documentation of your design choices

[bonus]. Provide agent/model telemetry for explainability.

Thoughts To-DO: 
1. take a small randomized batch -> run 5+ LLMs: 4 open-source, 2 close-source (select top 3)
2. top 3 LLMs in full batch
3. potential inconsistencies in ./test-cases (e.g. actual output / expect output)

4-6 hrs lay-out: (write done tasks on https://toggl.com/)
hr 1: plan, act on the goals, understand the test data
hr 2: baseline test cases (10 jsons) - > 5+ LLMs + preliminary data analysis + reasoning traces -> pick top 3 LLMs for later
hr 3: understand the accuracy gap from preliminary data + methods to improvement (e.g. RAG on reference PDF to reduce hallucinations)
hr 4-5: make training /testing split + top 3 LLMs run on all cases + data analysis (accuracy + what policy(s) are used in predictions: family of similar procedures CPT, ICD10 codes)
hr 6: clean up codes + documentation


Overfitted results or training on the answers will not be accepted. You may hold out a subset of test cases for validation during development.
Obviously you may not be able to implement everything you want in the allotted time. That's ok. Be prepared to justify why you prioritized certain deliverables over others, and in the final interview we can discuss how you would extend your solution for scale if you had more time.

## Getting Started

Clone this repo and review a sample test case in `/test-cases` to understand the input format.

```
prior-auth-ai-assessment/
├── README.md
├── policies/           # Clinical guidelines PDFs
└── test-cases/         # Prior auth requests with ground truth
```

## Assessment Process

### 1. Planning Session (Required - 30 min max)
Before starting, schedule a planning session with **amiya@arbiter.ai** to:
- Align on direction and scope
- Ask clarifying questions
- Discuss your proposed approach

### 2. Implementation
Build your solution as if you were a Senior AI Engineer at Arbiter.
We have deliberately not included fine-grained deliverables as we'd like to see how you decompose the problem space yourself - you may come up with ideas we didn't have, and we wouldn't want to bias you!

### 3. Submission
When complete:
1. Push your code to the repository
2. Email **amiya@arbiter.ai** to confirm completion
3. Include time tracking data (see below)

### 4. Technical Review (Live Session)
You will have a follow-up session where you will:
- Walk through your code and explain your decisions
- Answer questions about your implementation
- Potentially build a new feature live or whiteboard a system design for scaling/extending your solution
- **Screenshare is required**

## Rules & Guidelines

### Time Limit
- We suggest a **maximum 4-6 hours** of implementation time
- Use [Toggl](https://toggl.com) or similar to track your time and submit this to the hiring manager

### AI Assistant Usage
You are free to use AI assistants (Claude Code, Cursor, GitHub Copilot, etc.).

**However, you must:**
1. **Understand all output** - You will be asked to explain any code in detail
2. **Show your work** - Include any context files used to guide AI agents in your commit
   - Example: If using Claude Code, planning files are saved to `~/.claude/plans/`
   - Include any `.md` files, plans, or context documentation you created in your git commits
3. **Be prepared to modify** - You may be asked to edit or extend AI-generated code live

### Evaluation Criteria
| Category       | Description                                                                                                     |
|----------------|-----------------------------------------------------------------------------------------------------------------|
| Accuracy       | Correct decisions matching expected output and reasoning                                                        |
| Code Quality   | Clean, maintainable, well-structured code                                                                       |
| Communication  | Both written and verbal. Documentation and context '.md' files should show clarity of thought                   |
| Prioritization | Given limited time, order of implementation and scope should have sound business and engineering justifications |

## Hints

1. **Start with one test case** - Get a single case (eg- MRI-LUMBAR) working end-to-end before scaling
2. **Policy structure matters** - The PDFs have specific sections for different indications
3. **Clinical narrative is key** - Most decision criteria come from parsing the clinical notes
4. **Simplify first** - For example, MORE-INFO-NEEDED cases can be treated as DENY to start, as this would route to a Human-In-The-Loop in production. Document any similar, practical assumptions in your planning docs.
5. **Validate data is clean** - There may be minor inconsistencies in our provided test cases

## Reference Materials

### Policy Documents

The following Payer Policy PDFs can be found in the `/policies` folder:

| Policy | Covers | Download URL |
|--------|--------|--------------|
| MSK Imaging Guidelines | Knee, Hip, Ankle, Shoulder, Elbow, Pelvis MRIs | [Download](https://www.evicore.com/sites/default/files/clinical-guidelines/2025-05/Cigna_Musculoskeletal%20Imaging%20Guidelines_V2.0.2025_Eff05.15.2025_pub03.28.2025upd05.23.2025.pdf) |
| Spine Imaging Guidelines | Cervical, Thoracic, Lumbar Spine MRIs | [Download](https://www.evicore.com/sites/default/files/clinical-guidelines/2024-11/Cigna_Spine%20Imaging%20Guidelines_V1.1.2025_Eff02.14.2025_pub11.27.2024.pdf) |

### Test Case Format

Review any test case in `/test-cases` (e.g., `MRI-KNEE-APPROVE-1.json`) to see the input format. Each file contains an `input` object with the prior auth request and an `expected_output` object with the ground truth decision.

#### Expected Output Schema
Your agent should produce decisions matching this schema:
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
If you do not have time to complete any of the fields, you may leave it blank and outline how you would generate a value if you had more time. Strong candidates will be able to complete all fields.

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

## Questions?

Contact **amiya@arbiter.ai** with any questions before or during the assessment.

---

Good luck!