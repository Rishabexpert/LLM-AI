graph TD
  subgraph Frontend
    A[FastAPI Router]
  end
  subgraph Backend
    B[Property Generation Service]
    C[User Operations Service]
    D[Scheduler Service]
    E[Database]
    F[External Services]
    G[Property Model Services]
    H[Description Stats Service]
  end
  A --> B
  A --> C
  B --> D
  B --> E
  B --> F
  B --> G
  B --> H
  C --> E
  C --> G
  D --> F