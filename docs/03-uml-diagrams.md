# 03 · UML and design diagrams

Every diagram here is Mermaid, so GitHub renders it inline. To export one as an image, paste the block into mermaid.live and download SVG.

Contents:

1. Use case diagram
2. Component diagram
3. Class diagram
4. Sequence — upload and process
5. Sequence — cook-along
6. Activity diagram — agent step
7. State diagram — job lifecycle
8. Entity-relationship — DynamoDB
9. Deployment diagram
10. Screen navigation graph

---

## 1. Use case diagram

```mermaid
flowchart LR
    COOK(("Cook<br/>(dadi)"))
    KEEPER(("Family<br/>member"))
    ADMIN(("Developer"))

    UC1["Record cooking video"]
    UC2["Upload video"]
    UC3["Watch processing status"]
    UC4["Read generated recipe"]
    UC5["Inspect an andaaz estimate<br/>(cue photo + voice clip)"]
    UC6["Correct a quantity"]
    UC7["Approve recipe"]
    UC8["Cook in cook-along mode"]
    UC9["Share recipe link"]
    UC10["Run pipeline locally"]
    UC11["View pipeline execution"]

    COOK --> UC1
    UC1 -.->|"include"| UC2
    KEEPER --> UC2
    KEEPER --> UC3
    UC3 -.->|"include"| UC4
    KEEPER --> UC4
    UC4 --> UC5
    KEEPER --> UC6
    KEEPER --> UC7
    KEEPER --> UC8
    KEEPER --> UC9
    UC6 -.->|"extend"| UC4
    ADMIN --> UC10
    ADMIN --> UC11
```

## 2. Component diagram

```mermaid
flowchart TB
    subgraph fe["frontend/ (React PWA)"]
        R1["UploadScreen"]
        R2["ProcessingScreen"]
        R3["RecipeScreen"]
        R4["ReviewScreen"]
        R5["CookAlongScreen"]
        API["api/client.ts<br/>fetch + poll"]
        STORE["state/job.ts<br/>single job store"]
        MOCK["api/sample.ts<br/>fixtures"]
        API --> STORE
        MOCK --> STORE
        STORE --> R2
        STORE --> R3
        R3 --> R4
        R4 --> R5
    end

    subgraph be["backend/ (AWS SAM)"]
        subgraph apil["src/api"]
            C1["upload_url"]
            C2["create_job"]
            C3["get_job"]
        end
        subgraph stages["src/stages"]
            P1["extract_audio"]
            P2["start_transcribe"]
            P3["check_transcribe"]
            P4["sample_frames"]
            P5["agent_steps"]
            P6["assemble_recipe"]
        end
        SH["src/shared<br/>models · ddb · prompts · s3keys"]
        SM["statemachine/pipeline.asl.json"]
    end

    API -->|"HTTP JSON"| C1
    API -->|"HTTP JSON"| C2
    API -->|"HTTP JSON (poll)"| C3
    C2 --> SM
    SM --> P1 --> P2 --> P3 --> P4 --> P5 --> P6
    C1 --> SH
    C2 --> SH
    C3 --> SH
    P1 --> SH
    P5 --> SH
    P6 --> SH
```

## 3. Class diagram

```mermaid
classDiagram
    class Job {
        +str jobId
        +str dishName
        +str status
        +str s3Key
        +str failedAt
        +int createdAt
        +int updatedAt
        +list~RecipeStep~ steps
        +to_api() dict
    }

    class RecipeStep {
        +int step
        +str said
        +str saidRoman
        +str estimate
        +str confidence
        +str cue
        +float start
        +float end
        +str frameKey
        +bool verified
        +str approvedBy
    }

    class AndaazPhrase {
        +str text
        +float start
        +float end
        +str kind
        +float confidence
    }

    class FrameRef {
        +str key
        +float timestamp
        +str label
    }

    class TranscriptWord {
        +str word
        +float start
        +float end
    }

    class Transcript {
        +list~TranscriptWord~ words
        +str fullText
        +window(start, end) str
    }

    class Estimate {
        +str quantity
        +str unit
        +float low
        +float high
        +str confidence
        +str cue
        +str reasoning
    }

    class PipelineStage {
        <<abstract>>
        +handle(event) dict
    }

    Job "1" *-- "many" RecipeStep
    RecipeStep "1" *-- "0..1" AndaazPhrase
    RecipeStep "1" --> "1" FrameRef
    Transcript "1" *-- "many" TranscriptWord
    AndaazPhrase --> Estimate : resolved by
    Estimate --> FrameRef : grounded in
    PipelineStage <|-- Job
```

## 4. Sequence — upload and process

```mermaid
sequenceDiagram
    autonumber
    actor U as Family member
    participant App as React app
    participant AG as API Gateway
    participant UL as upload_url λ
    participant CJ as create_job λ
    participant S3 as S3
    participant SFN as Step Functions
    participant DDB as DynamoDB
    participant BR as Bedrock

    U->>App: pick video, tap Upload
    App->>AG: POST /upload-url {filename, size, type}
    AG->>UL: invoke
    UL-->>App: {uploadUrl, s3Key} (15 min)
    App->>S3: PUT video (direct, presigned)
    S3-->>App: 200 ETag
    App->>AG: POST /jobs {s3Key, dishName}
    AG->>CJ: invoke
    CJ->>DDB: PutItem JOB#id / META status=QUEUED
    CJ->>SFN: StartExecution {jobId}
    CJ-->>App: 201 {jobId, statusUrl}
    App->>App: show Processing screen, start polling
    loop every 2.5 s
        App->>AG: GET /jobs/{id}
        AG->>DDB: Query JOB#id
        DDB-->>App: {status: RUNNING, stage: "Watching"}
    end
    SFN->>BR: InvokeModel (text + vision)
    BR-->>SFN: steps JSON
    SFN->>DDB: PutItem STEP#1..n + status=COMPLETE
    App->>AG: GET /jobs/{id}
    DDB-->>App: {status: COMPLETE, recipe: {...}}
    App->>U: Recipe screen appears
```

## 5. Sequence — cook-along

```mermaid
sequenceDiagram
    autonumber
    actor U as First-time cook
    participant App as Cook-along screen
    participant V as <video> element
    participant A as <audio> (voice clip)
    participant P as Polly (pre-generated)

    U->>App: tap "Start cooking"
    App->>App: show step 1, font 28px
    U->>App: tap "Sun lo" (listen)
    App->>A: play clip [start, end]
    A-->>U: dadi's voice: "doodh thoda sa daalna"
    U->>App: tap "Done, next"
    App->>V: seek to step n start time
    V-->>App: frame of the moment
    App->>App: advance to step n+1
    U->>App: tap "Confirm with dadi" on a medium-confidence step
    App->>App: mark verified locally, queue for review
```

## 6. Activity diagram — how one andaaz phrase becomes a step

```mermaid
flowchart TD
    A["Transcript with word timestamps"] --> B["LLM pass 1:<br/>group into recipe steps"]
    B --> C{"Vague phrase found?"}
    C -->|no| D["Step with no estimate"]
    C -->|yes| E["Mark phrase span [start,end]"]
    E --> F["Select frames within ±4 s of span"]
    F --> G["Vision pass:<br/>describe what is in the frames"]
    G --> H["Vision pass 2:<br/>estimate quantity vs reference object"]
    H --> I{"Confidence"}
    I -->|high| J["estimate + cue, verified=false"]
    I -->|medium or low| K["estimate + cue +<br/>'Confirm with dadi' flag"]
    J --> L["Validate JSON against schema"]
    K --> L
    L --> M{"Valid?"}
    M -->|no| N["Retry once, then fall back<br/>to deterministic parser"]
    M -->|yes| O["Write STEP#n to DynamoDB"]
    N --> O
    D --> O
    O --> P["assemble_recipe"]
```

## 7. State diagram — job lifecycle

```mermaid
stateDiagram-v2
    [*] --> QUEUED
    QUEUED --> RUNNING: Step Functions started
    RUNNING --> RUNNING: stage completes
    RUNNING --> COMPLETE: assemble_recipe wrote steps
    RUNNING --> FAILED: any stage error after retries
    COMPLETE --> REVIEWED: family tapped "Dadi approved"
    REVIEWED --> REVIEWED: further edits
    FAILED --> [*]
    COMPLETE --> [*]
    REVIEWED --> [*]

    note right of RUNNING
        Frontend shows the stage name:
        Listening / Watching / Understanding / Writing
    end note
    note right of FAILED
        failedAt names the stage so the UI can
        say "Could not read the audio"
    end note
```

## 8. Entity-relationship — DynamoDB single table

```mermaid
erDiagram
    JOB ||--o{ STEP : contains
    JOB {
        string pk "JOB#<jobId>"
        string sk "META"
        string jobId
        string dishName
        string status "QUEUED|RUNNING|COMPLETE|FAILED"
        string s3Key
        string audioKey
        string transcriptKey
        string failedAt
        number createdAt
        number ttl "30 days"
    }
    STEP {
        string pk "JOB#<jobId>"
        string sk "STEP#<n>"
        number step
        string said
        string saidRoman
        string estimate
        string confidence "high|medium|low"
        string cue
        number start
        number end
        string frameKey
        boolean verified
        string approvedBy
    }
```

Access pattern table:

| Access pattern | Index | Query |
|---|---|---|
| Get job with steps | table | `PK = JOB#<id>` |
| List recent jobs | GSI1 | `GSI1PK = "RECENT"`, sort by `createdAt` desc |
| Find unverified steps | GSI2 | `GSI2PK = "UNVERIFIED"` |

## 9. Deployment diagram

```mermaid
flowchart TB
    subgraph device["User device"]
        BROWSER["Browser<br/>React build (static)"]
    end

    subgraph aws["AWS account · ap-south-1"]
        subgraph hosting["Static hosting"]
            AMP["Amplify Hosting<br/>or S3 + CloudFront"]
        end
        subgraph edge["API"]
            APIGW["API Gateway HTTP API<br/>+ CORS"]
            LAM["Lambdas (python3.12)<br/>+ 2 container images for ffmpeg"]
        end
        subgraph orch["Orchestration"]
            SFN["Step Functions Standard"]
        end
        subgraph ai["AI services"]
            TR["Transcribe"]
            BR["Bedrock"]
            POL["Polly"]
        end
        subgraph store["Storage"]
            S3R[("S3 raw")]
            S3A[("S3 artifacts")]
            DDB[("DynamoDB + 2 GSIs")]
        end
        subgraph obs["Observability"]
            CW["CloudWatch logs<br/>+ dashboard"]
        end
    end

    BROWSER -->|"HTTPS"| AMP
    BROWSER -->|"HTTPS JSON"| APIGW
    BROWSER -->|"presigned PUT"| S3R
    APIGW --> LAM
    LAM --> SFN
    SFN --> LAM
    LAM --> TR
    LAM --> BR
    LAM --> POL
    LAM --> S3A
    LAM --> DDB
    LAM --> CW
```

## 10. Screen navigation graph

```mermaid
flowchart LR
    S1["1 · Record / Upload"] -->|"video selected"| S2["2 · Processing"]
    S2 -->|"status COMPLETE"| S3["3 · Recipe view"]
    S2 -->|"status FAILED"| S2F["2b · Error<br/>retry or pick another"]
    S2F --> S1
    S3 -->|"tap a step"| S3D["3b · Step detail<br/>cue photo + voice + estimate"]
    S3D -->|"edit quantity"| S4["4 · Review editor"]
    S3 -->|"Review"| S4
    S4 -->|"Dadi approved"| S3V["3c · Verified recipe"]
    S3V --> S5["5 · Cook-along"]
    S5 -->|"finish"| S6["Done · share card"]
```
