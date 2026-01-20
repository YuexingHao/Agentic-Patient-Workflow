# Novitas V2: The Proactive Health Engine

## System Architecture

```mermaid
graph TD
    subgraph "User Layer"
        User((User))
        AppHome[App Home Screen]
    end

    subgraph "Input Modes"
        Feed[📋 Health Feed]
        TextQuery[💬 Text Query]
        VoiceQuery[🎙️ Voice Query]
    end

    subgraph "Data Sources"
        Claims[(Claims History)]
        Policy[(Insurance Plan)]
        Health[(Medical Record)]
        Location[(Location)]
        Providers[(Provider DB)]
    end

    subgraph "Intelligence Layer"
        subgraph "Background Scanners"
            S1[💰 Price Arbitrage]
            S2[🎁 Benefit Discovery]
            S3[⚠️ Error Detection]
            S4[📅 Preventive Care]
        end
        
        Agent[🧠 Concierge Agent]
    end

    subgraph "Output Actions"
        Cards[Recommendation Cards]
        Guidance[Guided Navigation]
        VoiceExec[📞 Voice Execution]
    end

    subgraph "External World"
        Providers2[Doctors & Payors]
    end

    %% User Entry Points
    User --> AppHome
    AppHome --> Feed
    AppHome --> TextQuery
    AppHome --> VoiceQuery

    %% Data flows to Scanners
    Claims --> S1 & S3
    Policy --> S2
    Health --> S4
    
    %% Scanners output to Feed
    S1 -->|Cheaper option| Cards
    S2 -->|Unused benefit| Cards
    S3 -->|Billing error| Cards
    S4 -->|Checkup due| Cards
    
    Cards --> Feed

    %% Query flows to Agent
    TextQuery --> Agent
    VoiceQuery --> Agent
    
    %% Agent has context
    Health -.->|Context| Agent
    Policy -.->|Context| Agent
    Providers -.->|Options| Agent
    Location -.->|Proximity| Agent

    %% Agent outputs
    Agent --> Guidance
    Guidance -->|User approves| VoiceExec
    
    %% Execution
    VoiceExec -->|Books/Calls| Providers2
    Providers2 -->|Confirmation| Feed

    %% Styling
    style Agent fill:#e1bee7,stroke:#333,stroke-width:2px
    style Feed fill:#bbdefb,stroke:#333,stroke-width:2px
    style VoiceExec fill:#ffccbc,stroke:#333,stroke-width:2px
    style Cards fill:#c8e6c9,stroke:#333,stroke-width:2px
```

## User Journeys

### Journey 1: Passive Discovery (Feed)
```
User opens app → Sees Feed → Card: "Dr. Y is 30% cheaper for your procedure"
→ Taps "Switch" → Voice Agent books new appointment
```

### Journey 2: Active Query (Voice/Text)
```
User: "My knee hurts when I run"
→ Agent: "Sounds like a potential meniscus issue. You should see an orthopedist."
→ Agent: "Here are 3 in-network options ranked by quality and distance."
→ User taps "Book" → Voice Agent calls office → Confirmation
```

## Component Summary

| Layer | Components | Purpose |
|-------|-----------|---------|
| **Input** | Feed, Text, Voice | Multiple entry points for user |
| **Data** | Claims, Policy, Health, Location | Context for personalization |
| **Intelligence** | Scanners + Agent | Background optimization + Active guidance |
| **Output** | Cards, Guidance, Voice Exec | Recommendations + Actions |
