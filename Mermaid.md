# Bitwarden Documentation Charts

This repository contains Mermaid.js diagrams documenting various Bitwarden scenarios, workflows, and edge cases for technical reference.

---

## PFI-200: SSO Login Fails with Pending Organization Invitation

### Problem Summary

When a user has a pending organization invitation in Bitwarden and attempts to log in via Enterprise Single Sign-On (SSO), the login fails with an error message:

> *"There was an unexpected error during single sign-on. User, '\<email\>', has already been invited to this organization, '\<org name\>'. Accept the invite in order to log in with SSO."*

The user must first accept the invitation to progress through the organization user status lifecycle before SSO can be used.

---

### Organization User Status Lifecycle

Users progress through these states when joining an organization:

```mermaid
stateDiagram-v2
    [*] --> Invited: Admin sends invitation
    Invited --> Accepted: User accepts invite
    Accepted --> Confirmed: Admin confirms & key exchange
    Confirmed --> Revoked: Admin revokes access
    Revoked --> Confirmed: Admin restores access

    note right of Invited: Status = 0<br/>Not linked to User account
    note right of Accepted: Status = 1<br/>User linked, awaiting confirmation
    note right of Confirmed: Status = 2<br/>Full member, can use SSO
    note right of Revoked: Status = -1<br/>Access suspended
```

---

### Member Decryption Options

Organizations can configure one of three decryption methods for SSO:

```mermaid
flowchart TB
    subgraph SSO["SSO Authentication (IdP)"]
        AUTH[User authenticates via SAML/OIDC]
    end

    AUTH --> DECRYPT{Member Decryption<br/>Option Configured}

    DECRYPT -->|Option 1| MP["Master Password"]
    DECRYPT -->|Option 2| KC["Key Connector"]
    DECRYPT -->|Option 3| TD["Trusted Devices"]

    subgraph MP_FLOW["SSO + Master Password"]
        MP --> MP1[User enters master password]
        MP1 --> MP2[Vault decrypted locally]
    end

    subgraph KC_FLOW["SSO + Key Connector"]
        KC --> KC1[Key Connector serves encryption key]
        KC1 --> KC2[Vault decrypted<br/>No master password needed]
        KC_REQ["Requirements:<br/>- Self-hosted only<br/>- Enterprise plan<br/>- User has no master password"]
    end

    subgraph TD_FLOW["SSO + Trusted Devices"]
        TD --> TD1{Device trusted?}
        TD1 -->|Yes| TD2[Device key decrypts vault]
        TD1 -->|No| TD3[Request device approval]
        TD3 --> TD4[Admin or existing device approves]
        TD4 --> TD2
        TD_REQ["Requirements:<br/>- Account Recovery policy<br/>- Single Organization policy<br/>- Require SSO policy"]
    end

    style MP fill:#4dabf7,stroke:#1971c2,color:#000000
    style KC fill:#fab005,stroke:#e67700,color:#000000
    style TD fill:#51cf66,stroke:#2f9e44,color:#000000
```

---

### Error Flow Diagram

> **Note**: This diagram assumes the user **already has a Bitwarden account** with the invited email address. The error occurs when the user goes directly to the login page instead of following the invitation link.

```mermaid
flowchart TD
    A[User receives org invitation email] --> B["User Status: INVITED (0)"]
    B --> C{How does user proceed?}

    C -->|Follows invite link| D[Directed to accept invitation]
    D --> E{Has existing account?}
    E -->|Yes| F[Prompted to log in with<br/>Email + Master Password]
    E -->|No| G[Prompted to create account<br/>or use SSO with JIT]

    C -->|Goes to login page directly| H{Login method?}

    H -->|Via SSO| I[SSO Authentication with IdP]
    I --> J[IdP returns success + email assertion]
    J --> K{Bitwarden checks<br/>OrganizationUser status}
    K -->|Status != CONFIRMED| L["ERROR: Must accept invite first"]
    L --> M[Display error message with Request ID]

    H -->|Via Email + Master Password| N["Login successful"]
    N --> O[User can now accept invitation from vault]
    O --> P["User Status: ACCEPTED (1)"]
    P --> Q[Admin confirms user OR auto-confirm enabled]
    Q --> R["User Status: CONFIRMED (2)"]
    R --> S["User can now use SSO"]

    F --> O
    G -->|Trusted Devices + JIT| T["Account created & CONFIRMED"]
    T --> S

    style L fill:#ff6b6b,stroke:#ff3333,color:#000000
    style N fill:#51cf66,stroke:#2ecc71,color:#000000
    style S fill:#51cf66,stroke:#2ecc71,color:#000000
    style B fill:#ffd43b,stroke:#fab005,color:#000000
    style P fill:#ffd43b,stroke:#fab005,color:#000000
    style R fill:#51cf66,stroke:#2ecc71,color:#000000
    style T fill:#51cf66,stroke:#2ecc71,color:#000000
```

---

### Correct Workflow: SSO with Master Password

```mermaid
sequenceDiagram
    participant Admin as Org Admin
    participant BW as Bitwarden Server
    participant User as Invited User
    participant IdP as Identity Provider

    Note over Admin,IdP: Phase 1: Invitation & Acceptance
    Admin->>BW: Invite user to organization
    BW->>User: Send invitation email
    Note over User: Status: INVITED (0)

    User->>BW: Log in with Email + Master Password
    BW->>User: Login successful
    User->>BW: Accept organization invitation
    Note over User: Status: ACCEPTED (1)

    alt Auto-confirm enabled
        BW->>BW: Auto-confirm user
    else Manual confirmation
        Admin->>BW: Confirm user membership
    end
    Note over User: Status: CONFIRMED (2)

    Note over Admin,IdP: Phase 2: SSO Login Available
    User->>BW: Initiate SSO login
    BW->>IdP: Redirect to IdP
    IdP->>User: Present login page
    User->>IdP: Authenticate
    IdP->>BW: Return SAML/OIDC assertion
    BW->>BW: Verify user is CONFIRMED
    BW->>User: Request master password
    User->>BW: Enter master password
    BW->>User: Vault decrypted, login complete
```

---

### Correct Workflow: SSO with Trusted Devices

```mermaid
sequenceDiagram
    participant Admin as Org Admin
    participant BW as Bitwarden Server
    participant User as New User
    participant Device as User Device
    participant IdP as Identity Provider

    Note over Admin,IdP: Phase 1: Setup & First Login
    Admin->>BW: Enable Trusted Devices decryption
    Admin->>BW: Invite user to organization
    BW->>User: Send invitation email

    User->>BW: Click "Log in with SSO" from invite
    BW->>IdP: Redirect to IdP
    User->>IdP: Authenticate
    IdP->>BW: Return assertion
    Note over User: JIT Provisioning: Account created
    Note over User: Status: CONFIRMED (via JIT)

    Note over Admin,IdP: Phase 2: Device Trust Establishment
    BW->>User: Prompt: "Trust this device?"
    User->>BW: Request device approval

    alt Admin Approval
        BW->>Admin: Device approval request
        Admin->>BW: Approve device
    else Existing Trusted Device
        BW->>Device: Approval request
        Device->>BW: Approve from trusted device
    end

    BW->>User: Device trusted, vault decrypted
    Note over Device: Device Key stored locally

    Note over Admin,IdP: Phase 3: Subsequent Logins
    User->>BW: SSO login on trusted device
    BW->>IdP: Authenticate
    IdP->>BW: Assertion
    Device->>BW: Provide Device Key
    BW->>User: Vault decrypted automatically
```

---

### Reproduction Steps

```mermaid
flowchart TD
    subgraph Prerequisites
        P1[Org with SSO enabled]
        P2[Admin account]
        P3[Test email you control]
        P4[Decryption: Master Password]
    end

    subgraph Step1["Step 1: Create Invitation"]
        S1A[Admin opens Org Management] --> S1B[Navigate to People/Invitations]
        S1B --> S1C[Invite test email]
        S1C --> S1D["Leave user in INVITED state"]
    end

    subgraph Step2["Step 2: Attempt SSO Login"]
        S2A[Open incognito browser] --> S2B[Go to Bitwarden login]
        S2B --> S2C[Select 'Log in with SSO']
        S2C --> S2D[Enter invited email]
        S2D --> S2E[Complete IdP authentication]
    end

    subgraph Result["Step 3: Result"]
        R1["ERROR: User status not CONFIRMED"]
        R2[Request ID shown]
    end

    Prerequisites --> Step1
    Step1 --> Step2
    Step2 --> Result

    style R1 fill:#ff6b6b,stroke:#ff3333,color:#000000
```

---

### Key Considerations

```mermaid
mindmap
  root((SSO + Invite<br/>Behavior))
    User Provisioning
      JIT creates user on SSO
      SCIM syncs users
      Manual invitation
      All require user acceptance
    Member Decryption
      Master Password
      Key Connector
      Trusted Devices
    SSO Configuration
      SAML 2.0
      OIDC
      Enforce SSO policy
    User Status Flow
      Invited - 0
      Accepted - 1
      Confirmed - 2
      Revoked - -1
    Email Matching
      IdP assertion email
      Case sensitivity
      NameID format
    Environment
      Cloud
      Self-hosted
      Key Connector requires self-hosted
```

### Reference
- **Bitwarden Version**: 2023.2.0 (from screenshot)

#### Bitwarden Documentation
- [Member Decryption Options](https://bitwarden.com/help/sso-decryption-options/)
- [About Trusted Devices](https://bitwarden.com/help/about-trusted-devices/)
- [About Key Connector](https://bitwarden.com/help/about-key-connector/)
- [About SSO](https://bitwarden.com/help/about-sso/)

#### Server Code References
- `src/Core/AdminConsole/Enums/OrganizationUserStatusType.cs` - User status enum
- `src/Identity/IdentityServer/RequestValidators/BaseRequestValidator.cs` - SSO validation logic

