# Diagrams for the reviews

GitHub draws these automatically. Take screenshots, or paste the code into [mermaid.live](https://mermaid.live) to export pictures.

## 1. Architecture
```mermaid
flowchart LR
  subgraph M1[Module 1]
    W[Webcam] --> F[MediaPipe Face Landmarker] --> E[EAR and head position]
  end
  subgraph M2[Module 2]
    E --> C{Deliberate or natural?}
  end
  subgraph M3[Module 3]
    C -->|deliberate| B[Phrase board] --> S[Sentence: AI or template] --> V[Voice]
  end
  subgraph M4[Module 4]
    B -->|urgent, confirmed| T[Telegram]
    B -->|urgent, confirmed| X[ESP32 buzzer and LED]
    B --> L[(SQLite log)] --> D[Dashboard]
  end
```

## 2. Use cases
```mermaid
flowchart LR
  P((Patient)) --- U1([Choose phrases by blinking])
  P --- U2([Go back or cancel])
  P --- U3([Call the nurse])
  G((Caregiver)) --- U4([Calibrate and choose language])
  N((Nurse)) --- U5([Receive alert])
  N --- U6([Acknowledge])
  N --- U7([View dashboard])
  U3 -.-> U5
```

## 3. Data flow, level 0
```mermaid
flowchart LR
  P[Patient] -->|face video| S((BlinkTalk))
  S -->|spoken sentence| P
  S -->|alert| N[Nurse]
  N -->|acknowledgement| S
  S -->|request history| N
```

## 4. Data flow, level 1
```mermaid
flowchart LR
  P[Patient] -->|video| A((1 Track face))
  K[(Calibration)] --> A
  A -->|blink measurements| B((2 Classify blink))
  M[(Blink model)] --> B
  B -->|select| C((3 Run board))
  A -->|head movement| C
  C -->|picks| D((4 Make sentence)) -->|audio| P
  C -->|urgent pick| E((5 Alert nurse)) --> N[Nurse]
  N -->|button| E
  D --> L[(Request log)]
  E --> L
```

## 5. Flowchart of one selection
```mermaid
flowchart TD
  A[Highlight next row or tile] --> B{Eyes closed?}
  B -->|no| A
  B -->|yes| C[Highlight waits]
  C --> D{Closed 3 s or more?}
  D -->|yes| R[Rest: pause scanning]
  D -->|no, eyes opened| E{Deliberate?}
  E -->|no| A
  E -->|yes| F{Row or tile?}
  F -->|row| G[Scan tiles in this row] --> A
  F -->|tile| H{Urgent?}
  H -->|yes| I{Second blink within 5 s?}
  I -->|no| A
  I -->|yes| J[Alert nurse]
  H -->|no| K[Add to sentence]
  K --> L{3 picks or Speak?}
  L -->|no| A
  L -->|yes| M[Make sentence and speak]
```

## 6. Alert sequence
```mermaid
sequenceDiagram
  participant P as Patient
  participant L as Laptop
  participant T as Telegram
  participant E as ESP32
  participant N as Nurse
  P->>L: Call nurse + confirmation blink
  par at the same time
    L->>T: Urgent message
    L->>E: /alert
    L->>L: Alarm sound
  end
  loop every second
    L->>E: /status
  end
  N->>E: Presses button
  E-->>L: acknowledged
  L->>P: "The nurse has seen your request"
```

## 7. ESP32 circuit
Use the Wokwi drawing (`firmware/blinktalk_esp32/diagram.json`); steps are in the [build guide](guides/ESP32_BUILD.md).
