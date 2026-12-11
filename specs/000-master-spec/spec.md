# CipherScope
## Master Product Specification

**Product name:** CipherScope  
**Tagline:** Know your cryptography. Prepare for what's next.  
**Document type:** Master Product Requirements and Technical Specification  
**Version:** 1.0  
**Status:** Initial specification  
**Development approach:** Solo development, learning-driven, incremental delivery  
**Primary language:** Python, TypeScript  
**Product category:** Application Security / Cryptographic Inventory / Post-Quantum Readiness

---

# 1. Product Overview

## 1.1 What is CipherScope?

CipherScope is a developer-focused cryptographic discovery and post-quantum readiness platform that helps engineering teams understand how cryptography is used across their software systems, identify cryptographic mechanisms that may be vulnerable to future quantum computing capabilities, and plan appropriate migration strategies.

Modern applications depend on cryptography across authentication, authorization, API communication, data protection, digital signatures, certificates, and infrastructure configuration.

However, many engineering teams lack a centralized understanding of:

- Which cryptographic algorithms their applications use.
- Where those algorithms are implemented or configured.
- Which cryptographic operations depend on RSA, elliptic-curve cryptography, or other quantum-vulnerable mechanisms.
- Which components may require migration to post-quantum cryptography.
- What migration alternatives are appropriate for different use cases.
- How conventional and post-quantum cryptographic algorithms compare in practical performance.

CipherScope aims to make this information discoverable, understandable, and actionable.

## 1.2 Problem Statement

Cryptographic dependencies are often distributed across application source code, third-party libraries, configuration files, infrastructure definitions, authentication systems, and communication protocols.

This creates several problems:

1. Cryptographic usage is difficult to inventory across an entire application.
2. Developers may not know which algorithms are being used indirectly through libraries or configurations.
3. Organizations may not understand their exposure to future quantum-enabled cryptographic attacks.
4. Migration from conventional cryptography to post-quantum alternatives requires technical knowledge and planning.
5. Engineering teams lack accessible tools for comparing conventional and post-quantum cryptographic implementations.

CipherScope addresses these problems through automated discovery, contextual assessment, benchmarking, and migration guidance.

## 1.3 Product Vision

Build a reliable engineering platform that gives developers visibility into their cryptographic dependencies and provides a practical pathway toward post-quantum readiness.

## 1.4 Product Mission

Simplify cryptographic discovery, improve understanding of cryptographic risks, and make post-quantum migration planning more accessible to software engineering teams.

## 1.5 Product Positioning

CipherScope is:

- A cryptographic inventory platform.
- A static cryptographic discovery tool.
- A post-quantum readiness assessment platform.
- A cryptographic benchmarking environment.
- A migration planning and reporting tool.

CipherScope is not:

- A penetration testing platform.
- A general-purpose vulnerability scanner.
- A replacement for a professional security audit.
- A guarantee that an application is quantum-safe.
- An automated cryptographic migration system.
- A tool that requires access to a quantum computer.

The product must communicate these distinctions clearly.

---

# 2. Product Goals and Success Criteria

## 2.1 Primary Goals

1. Discover cryptographic usage in supported application source code and configuration files.
2. Normalize discovered cryptographic usage into a consistent data model.
3. Assess discovered mechanisms against documented post-quantum security considerations.
4. Explain the significance of findings in language developers can understand.
5. Recommend suitable migration paths based on the cryptographic operation and application context.
6. Benchmark selected conventional and post-quantum cryptographic algorithms.
7. Generate useful reports that engineering teams can use for technical planning.

## 2.2 Secondary Goals

- Provide a clean developer-oriented dashboard.
- Maintain historical scan records.
- Allow comparison between scans.
- Provide transparent detection evidence and confidence levels.
- Make the scanner independently usable outside the web platform.
- Establish an extensible rule architecture for future languages and cryptographic mechanisms.

## 2.3 Success Criteria

The project will be considered successful when:

- A developer can create a project and submit its source archive.
- CipherScope can safely inspect supported source files and configurations.
- The scanner can identify supported cryptographic patterns with documented confidence.
- Findings are normalized and persisted.
- The assessment engine can distinguish different cryptographic operations and their security implications.
- Developers receive contextual recommendations.
- Benchmark runs produce reproducible, clearly qualified measurements.
- Users can view scan history and generate reports.
- The platform passes its documented security and quality acceptance tests.

---

# 3. Target Users

## 3.1 Backend Engineers

Need to understand cryptographic dependencies in authentication, APIs, data protection, and backend services.

## 3.2 Security Engineers

Need visibility into cryptographic mechanisms, potential weaknesses, and migration priorities.

## 3.3 DevSecOps Engineers

Need to incorporate cryptographic inventory and readiness checks into engineering workflows.

## 3.4 Software Architects

Need to evaluate cryptographic choices and plan long-term system architecture changes.

## 3.5 Engineering Teams

Need an accessible way to understand the cryptographic posture of applications they maintain.

---

# 4. Product Scope

CipherScope will be developed through six major product milestones.

| Milestone | Module | Primary responsibility |
|---|---|---|
| M1 | Cryptographic Scanner | Discover cryptographic usage |
| M2 | PQC Assessment Engine | Evaluate findings and classify readiness |
| M3 | Backend Platform | APIs, persistence, authentication, scan orchestration |
| M4 | Benchmark Engine | Compare cryptographic performance |
| M5 | Frontend Platform | Developer dashboard and user experience |
| M6 | Production Readiness | Security hardening, observability and deployment |

The milestones describe implementation order, not separate products. Each module must integrate into the same overall platform.

---

# 5. Functional Requirements

## 5.1 User Authentication and Account Management

**Priority:** High  
**Milestone:** M3

Users must be able to:

- Register an account.
- Authenticate securely.
- Log out.
- Access protected resources.
- Manage basic account information.
- View only resources they are authorized to access.

Security requirements:

- Passwords must never be stored in plaintext.
- Password hashing must use a suitable password-hashing algorithm.
- Authentication tokens must have defined expiry and validation rules.
- Authorization must be enforced on the backend.
- Sensitive authentication data must not appear in logs.
- Authentication endpoints must have appropriate rate limiting.

The initial implementation will support individual user accounts.

Organization management, team invitations, enterprise SSO, and role hierarchies are outside the initial MVP.

## 5.2 Project Management

**Priority:** High  
**Milestone:** M3 and M5

Users must be able to:

- Create a project.
- View their projects.
- Update project metadata.
- Delete a project.
- Upload a project archive.
- View project scan history.
- Open project-level cryptographic findings.

Project metadata should include:

- Project name.
- Description.
- Primary programming language, where known.
- Project creation date.
- Last updated date.
- Owner.
- Scan statistics.

A project can contain multiple scan records.

Deleting a project must follow a clearly defined data-retention and cascading-deletion policy.

## 5.3 Source Code and Configuration Upload

**Priority:** High  
**Milestone:** M3

The platform must accept supported source-code archives for scanning.

Initial upload format:

- ZIP archives.

The system must:

- Validate uploaded file types.
- Enforce maximum upload size.
- Enforce maximum extracted file count.
- Enforce maximum extraction depth.
- Prevent ZIP path traversal.
- Reject or safely handle symbolic links.
- Prevent extraction outside the intended workspace.
- Avoid executing uploaded files.
- Avoid importing uploaded application modules.
- Exclude sensitive files by default.
- Handle malformed archives safely.
- Clean up temporary files after processing according to retention policy.

The upload pipeline must never trust filenames, file extensions, MIME types, or archive metadata as proof that a file is safe.

The scanner must not require network access to inspect uploaded projects.

## 5.4 Cryptographic Discovery Engine

**Priority:** Critical  
**Milestone:** M1

The scanner is the foundational component of CipherScope.

It must discover cryptographic usage across supported application source code and configuration files.

### Initial supported targets

**Programming languages**

- Python.
- JavaScript.
- TypeScript.

**Structured configuration formats**

- JSON.
- YAML.
- TOML.

**Infrastructure and service configuration**

- Dockerfile.
- Nginx configuration.
- OpenSSL configuration.
- SSH configuration.

Additional languages and formats may be introduced in future releases.

### Cryptographic categories

The scanner should discover patterns associated with:

**Asymmetric cryptography**

- RSA.
- Elliptic-curve cryptography.
- Ed25519.
- ECDSA.
- ECDH.
- Relevant key-generation and signing operations.

**Symmetric cryptography**

- AES.
- ChaCha20.
- Other supported symmetric encryption mechanisms.

**Hashing**

- SHA-256.
- SHA-384.
- SHA-512.
- SHA-1.
- MD5.

**Message authentication**

- HMAC.
- Relevant keyed-hash constructions.

**Authentication and token signing**

- JWT signing and verification.
- RS256.
- RS384.
- RS512.
- ES256.
- ES384.
- ES512.
- EdDSA.
- HS256 and related HMAC-based algorithms.

**Transport security**

- TLS configuration.
- SSL configuration.
- Certificate algorithm references.
- Cipher-suite configuration.
- SSH host-key and authentication algorithm references.

### Detection approaches

Python:

- Python AST analysis.
- Import and alias resolution.
- Function-call analysis.
- Relevant argument inspection.
- Configuration inspection.

JavaScript and TypeScript:

- Syntax-aware parsing.
- Import analysis.
- Call-expression analysis.
- Relevant argument inspection.
- Configuration inspection.

Structured configuration:

- Appropriate JSON, YAML, and TOML parsers.
- Structured property inspection.
- Configuration-specific detection rules.

Other configuration files:

- Carefully designed parsers or rule-based text analysis.
- Regex may be used where appropriate, but must not be the sole basis for interpreting application code.

### Scanner responsibilities

The scanner must:

1. Discover supported files.
2. Identify applicable detection rules.
3. Parse supported source files where possible.
4. Execute detection rules.
5. Record findings.
6. Normalize results.
7. Deduplicate repeated detections.
8. Preserve source locations where applicable.
9. Assign detection confidence.
10. Produce deterministic output.

### Detection confidence

**High**

Strong evidence of actual cryptographic API usage or explicit cryptographic configuration.

**Medium**

Meaningful cryptographic configuration or references where actual runtime use is not established.

**Low**

Indirect evidence, such as dependency declarations or weakly contextualized algorithm references.

A dependency declaration must never automatically be presented as proof that an algorithm is actively used.

### Finding evidence

Every finding should contain enough sanitized evidence to help a developer understand why it was detected.

Evidence must not expose:

- Private keys.
- Passwords.
- API tokens.
- Credentials.
- Secret environment variables.
- Sensitive application data.

### Scanner output

The scanner must produce a documented, versioned output schema.

Illustrative structure:

```json
{
  "schema_version": "1.0",
  "scanner_version": "0.1.0",
  "scan_id": "scan_identifier",
  "summary": {
    "total_files": 0,
    "analyzed_files": 0,
    "skipped_files": 0,
    "total_findings": 0
  },
  "findings": [
    {
      "rule_id": "PY-RSA-001",
      "algorithm": "RSA",
      "operation": "digital_signature",
      "file_path": "app/auth.py",
      "line_number": 42,
      "language": "python",
      "confidence": "high",
      "evidence": "Sanitized evidence",
      "detection_method": "ast"
    }
  ]
}
```

This is an illustrative contract. The final schema must be defined in the M1 specification and maintained consistently.

The scanner must not assign final quantum-risk classifications. That responsibility belongs to M2.

## 5.5 Post-Quantum Readiness Assessment Engine

**Priority:** Critical  
**Milestone:** M2

The assessment engine evaluates normalized scanner findings and determines their post-quantum relevance.

It must operate independently from the scanner.

### Core responsibilities

- Classify detected cryptographic mechanisms.
- Interpret their cryptographic operation.
- Determine their relationship to known quantum attack models.
- Identify possible migration concerns.
- Associate appropriate post-quantum alternatives.
- Explain the reasoning behind each assessment.
- Assign a migration priority.
- Preserve uncertainty and contextual limitations.

### Important cryptographic distinctions

CipherScope must not classify all cryptography as equally vulnerable.

The assessment engine must distinguish:

**Public-key cryptography**

RSA and commonly deployed elliptic-curve schemes are vulnerable to sufficiently capable quantum computers running Shor's algorithm.

**Symmetric cryptography**

Grover's algorithm changes the security analysis of symmetric cryptography, but does not have the same effect as Shor's algorithm on RSA and ECC.

AES-256 generally provides a stronger quantum security margin than AES-128.

**Hash functions**

Hash functions are not broken by Shor's algorithm. Their quantum security considerations require a different analysis.

**Message authentication**

HMAC-based mechanisms must be evaluated separately from public-key signatures.

**Digital signatures**

RSA, ECDSA, and EdDSA must be distinguished from symmetric signing or authentication mechanisms.

### Relevant post-quantum standards

The initial assessment engine should recognize the following NIST standards:

- ML-KEM: FIPS 203.
- ML-DSA: FIPS 204.
- SLH-DSA: FIPS 205.

The system must understand their intended cryptographic roles.

ML-KEM is a key-encapsulation mechanism. It is not a drop-in replacement for a digital signature algorithm.

ML-DSA and SLH-DSA are digital-signature standards.

Recommendations must match the original cryptographic operation and application context.

### Assessment output

An assessment should include:

- Finding reference.
- Algorithm.
- Cryptographic operation.
- Quantum security classification.
- Risk explanation.
- Assessment confidence.
- Potential replacement or migration direction.
- Migration priority.
- Supporting references.
- Limitations or assumptions.

### Migration priority

The initial priority model should support:

- Critical.
- High.
- Medium.
- Low.
- Informational.

Priority must be based on documented rules rather than arbitrary scoring.

Where useful, the platform may consider:

- Algorithm and operation.
- Exposure.
- Data sensitivity.
- Expected data lifetime.
- Cryptographic dependency.
- Migration complexity.
- Detection confidence.

The initial MVP should not pretend to infer application exposure or business impact from source code alone. Missing context must be identified explicitly.

## 5.6 Migration Recommendation Engine

**Priority:** High  
**Milestone:** M2

CipherScope must provide practical migration guidance.

Each recommendation should explain:

1. What was detected.
2. Why it matters.
3. What the existing algorithm does.
4. Why its security assumptions may become problematic.
5. Which alternatives may be appropriate.
6. What engineering considerations are involved.
7. What additional context is required before migration.

Examples:

- RSA-based digital signatures may require evaluation of ML-DSA or SLH-DSA.
- ECDH-based key establishment may require evaluation of ML-KEM.
- AES usage requires a different analysis from RSA usage.
- HMAC-based authentication should not be incorrectly treated as equivalent to RSA signatures.

Recommendations must not automatically modify source code.

The platform must communicate that cryptographic migration requires compatibility testing, protocol support, key-management changes, and operational planning.

## 5.7 Benchmark Engine

**Priority:** High  
**Milestone:** M4

CipherScope must provide a controlled environment for comparing conventional and post-quantum cryptographic implementations.

### Initial benchmark categories

**Key encapsulation**

- Classical key-establishment baseline.
- ML-KEM variants.

**Digital signatures**

- RSA or ECDSA baselines where supported.
- ML-DSA variants.
- SLH-DSA variants.

### Benchmark measurements

Where supported, collect:

- Key-generation latency.
- Encapsulation latency.
- Decapsulation latency.
- Signing latency.
- Verification latency.
- Public-key size.
- Private-key size.
- Ciphertext size.
- Signature size.
- Memory consumption where reliable.

### Benchmark requirements

- Clearly identify the implementation and library version.
- Record hardware and software environment.
- Use repeatable test procedures.
- Perform warm-up runs where appropriate.
- Run multiple iterations.
- Report statistical summaries.
- Avoid presenting one measurement as universal performance.
- Distinguish cryptographic performance from application-level performance.

The benchmark engine must never claim that one algorithm is universally faster or more secure based solely on a single local benchmark.

### Initial implementation

Use supported, reputable cryptographic libraries and standardized algorithm implementations.

OpenSSL 3.5+ should be evaluated as a primary implementation option, including provider and algorithm availability.

liboqs may be evaluated as an additional implementation option where appropriate.

The implementation must document the exact algorithms, versions, providers, and platform limitations.

## 5.8 Dashboard and Frontend

**Priority:** High  
**Milestone:** M5

The frontend must provide an intuitive engineering-focused interface.

### Main dashboard

Display:

- Total projects.
- Total scans.
- Total cryptographic findings.
- Findings by algorithm family.
- Findings by confidence.
- Assessment priority distribution.
- Recent scan activity.
- Overall assessment summary.

Dashboard summaries must be derived from actual persisted data.

### Project interface

Users should be able to:

- Create projects.
- View project details.
- Upload project archives.
- Start scans.
- View scan status.
- Access scan history.

### Scan results interface

Display:

- Scan summary.
- Files analyzed.
- Files skipped.
- Findings.
- Algorithm distribution.
- Detection confidence.
- File locations.
- Sanitized evidence.

### Finding details

Each finding must have a detailed view containing:

- Algorithm.
- Operation.
- Detection rule.
- File path and line number.
- Detection confidence.
- Assessment classification.
- Explanation.
- Migration recommendations.
- Relevant references.

### Benchmark interface

Users should be able to:

- Select supported algorithms.
- Configure permitted benchmark parameters.
- Start benchmark runs.
- View benchmark results.
- Compare algorithm measurements.
- Understand benchmark limitations.

### Reports interface

Users should be able to:

- View previous reports.
- Generate reports.
- Export supported formats.
- Access project-level summaries.

### UI design principles

- Developer-oriented.
- Clean and restrained.
- Information-dense without becoming overwhelming.
- Clear distinction between detected facts and inferred assessments.
- Transparent explanations.
- Responsive layouts.
- Accessible components.
- Consistent visual hierarchy.

The UI must not use alarming security indicators to exaggerate uncertain findings.

## 5.9 Reporting Engine

**Priority:** High  
**Milestone:** M3 and M5

CipherScope must generate reports in:

- JSON.
- PDF.

Reports should include:

- Project information.
- Scan information.
- Scanner version.
- Scan summary.
- Cryptographic findings.
- Detection confidence.
- PQC assessments.
- Migration recommendations.
- Benchmark summaries where applicable.
- Methodology and limitations.
- Report generation date.

Reports must clearly distinguish:

- Observed scanner findings.
- Assessment-engine conclusions.
- Recommendations.
- Unverified assumptions.

---

# 6. Non-Functional Requirements

## 6.1 Security

Security is a core product requirement, not a final polishing task.

The system must:

- Never execute uploaded source code.
- Never import scanned application modules.
- Protect against archive path traversal.
- Restrict file access to approved scan directories.
- Enforce upload limits.
- Validate inputs.
- Enforce authorization on every protected resource.
- Protect authentication credentials.
- Sanitize logs and evidence.
- Avoid exposing private cryptographic material.
- Restrict worker permissions.
- Avoid unnecessary outbound network access.
- Protect database credentials.
- Use secure transport in production.
- Define data-retention and deletion policies.

The scanner must be treated as a security-sensitive parser processing untrusted input.

## 6.2 Reliability

- Malformed files must not crash an entire scan.
- A failed scan must produce a meaningful status and error record.
- Scan status transitions must be explicit.
- Database operations must maintain consistency.
- Failed jobs must be recoverable according to documented policies.

## 6.3 Performance

- File processing must be bounded.
- Large uploads must not exhaust available resources.
- Scanning must support incremental internal processing where useful.
- Long-running scans must not block API request handling.
- Benchmark execution must be isolated from normal API operations.

Performance targets must be established through measurement rather than invented before a working baseline exists.

## 6.4 Maintainability

- Modular architecture.
- Clear interfaces between modules.
- Type annotations.
- Structured logging.
- Automated tests.
- Database migrations.
- Documented configuration.
- Explicit architecture decisions.
- Versioned scanner rules and output schemas.

## 6.5 Observability

The production system should support:

- Structured application logs.
- Scan execution logs.
- Error tracking.
- Worker health checks.
- Scan duration metrics.
- Job status metrics.
- API request metrics.
- Benchmark execution metadata.

Do not log uploaded source code or sensitive cryptographic material.

---

# 7. Technical Architecture

## 7.1 Architecture Overview

CipherScope will use a modular monolithic architecture initially, with independently organized components and processes.

The initial system will not be split into microservices.

This keeps the deployment and operational complexity manageable for a solo developer while preserving clear boundaries between the scanner, assessment engine, backend, benchmark engine, and frontend.

## 7.2 Technology Stack

### Frontend

- Next.js.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.

### Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy 2.x.
- Alembic.

### Database

- PostgreSQL.

### Scanner

- Python AST.
- Syntax-aware JavaScript/TypeScript analysis.
- JSON parser.
- YAML parser.
- TOML parser.
- Configuration-specific analyzers.

### Cryptographic tooling

- OpenSSL 3.5+ where supported.
- Appropriate OpenSSL providers.
- liboqs where justified and supported.
- Reputable cryptographic libraries with documented algorithm support.

### Infrastructure

- Docker.
- Docker Compose.
- GitHub Actions.
- Linux-based deployment environment.

### Testing

- pytest.
- Vitest.
- Relevant frontend integration tests.
- API integration tests.
- Security-focused test fixtures.

### Development tools

- Visual Studio Code.
- Git.
- GitHub.
- Free and open-source development tooling wherever practical.

No paid coding agent or paid infrastructure dependency is required for the initial implementation.

## 7.3 Repository Structure

The project will use a monorepo.

```text
cipherscope/
│
├── apps/
│   └── web/
│       ├── src/
│       │   ├── app/
│       │   ├── components/
│       │   ├── features/
│       │   ├── hooks/
│       │   ├── lib/
│       │   └── types/
│       ├── public/
│       └── tests/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── workers/
│   │   └── main.py
│   ├── migrations/
│   └── tests/
│
├── packages/
│   ├── scanner/
│   │   ├── src/
│   │   │   └── cipherscope_scanner/
│   │   │       ├── analyzers/
│   │   │       ├── detectors/
│   │   │       ├── rules/
│   │   │       ├── models/
│   │   │       ├── engine/
│   │   │       └── reporting/
│   │   └── tests/
│   │
│   ├── assessment/
│   │   ├── src/
│   │   └── tests/
│   │
│   └── crypto_bench/
│       ├── src/
│       └── tests/
│
├── infrastructure/
│   ├── docker/
│   └── scripts/
│
├── docs/
│   ├── architecture/
│   ├── decisions/
│   └── security/
│
├── specs/
│   ├── 000-master-spec/
│   ├── 001-scanner-engine/
│   ├── 002-pqc-assessment/
│   ├── 003-backend-platform/
│   ├── 004-benchmark-engine/
│   ├── 005-frontend-platform/
│   └── 006-production-readiness/
│
├── tests/
│   └── integration/
│
├── .github/
│   └── workflows/
│
├── .gitignore
├── .pre-commit-config.yaml
├── Makefile
├── pyproject.toml
├── docker-compose.yml
└── README.md
```

Folders should be introduced when needed. Do not create empty scaffolding for every future component at project initialization.

## 7.4 Architectural Boundaries

### Scanner package

Responsible for:

- File discovery.
- Source analysis.
- Rule execution.
- Detection evidence.
- Finding normalization.
- Scanner output.

Must not depend on:

- FastAPI.
- PostgreSQL.
- Frontend.
- User authentication.
- Application database models.

It must be independently installable and usable.

### Assessment package

Responsible for:

- Cryptographic classification.
- Quantum security analysis.
- Assessment confidence.
- Migration priority.
- Recommendation generation.

Must consume normalized scanner findings rather than inspect uploaded files independently.

### Backend

Responsible for:

- Authentication.
- Project management.
- Upload management.
- Scan orchestration.
- Persistence.
- API endpoints.
- Authorization.
- Report generation coordination.

### Worker

Responsible for:

- Executing scans asynchronously.
- Updating scan status.
- Persisting normalized findings.
- Running assessment tasks when appropriate.
- Handling failures and retries.

Initially, use a database-backed job mechanism and a separate worker process. Redis and a dedicated message broker are not required for the first implementation.

### Benchmark package

Responsible for:

- Algorithm selection.
- Benchmark execution.
- Measurement collection.
- Environment metadata.
- Statistical summaries.

Benchmark execution should be isolated from ordinary API request handling.

### Frontend

Responsible for:

- User interaction.
- Project and scan management interfaces.
- Findings presentation.
- Assessment visualization.
- Benchmark visualization.
- Report access.

Business-critical security decisions must remain on the backend.

---

# 8. Data Model

The initial relational model should support the following entities.

## 8.1 User

Represents an authenticated platform user.

Important fields:

- id.
- email.
- password_hash.
- is_active.
- created_at.
- updated_at.

## 8.2 Project

Represents a user's application or software project.

Important fields:

- id.
- owner_id.
- name.
- description.
- primary_language.
- created_at.
- updated_at.

## 8.3 Scan

Represents one scanning operation.

Important fields:

- id.
- project_id.
- status.
- scanner_version.
- schema_version.
- source_archive_reference.
- started_at.
- completed_at.
- error_summary.
- summary_metadata.
- created_at.

Possible statuses:

- pending.
- queued.
- running.
- completed.
- failed.
- cancelled.

## 8.4 Finding

Represents a cryptographic detection.

Important fields:

- id.
- scan_id.
- rule_id.
- algorithm.
- algorithm_family.
- operation.
- file_path.
- line_number.
- language.
- confidence.
- detection_method.
- sanitized_evidence.
- created_at.

## 8.5 Assessment

Represents the assessment of a finding.

Important fields:

- id.
- finding_id.
- classification.
- risk_level.
- confidence.
- explanation.
- assessment_rule_version.
- created_at.

## 8.6 Recommendation

Represents a migration or remediation recommendation.

Important fields:

- id.
- assessment_id.
- title.
- description.
- recommended_algorithm.
- recommended_operation.
- priority.
- references.
- created_at.

## 8.7 BenchmarkRun

Represents one benchmark execution.

Important fields:

- id.
- project_id, nullable where appropriate.
- status.
- benchmark_configuration.
- implementation_metadata.
- environment_metadata.
- started_at.
- completed_at.
- created_at.

## 8.8 BenchmarkResult

Represents a measurement within a benchmark run.

Important fields:

- id.
- benchmark_run_id.
- algorithm.
- operation.
- metric_name.
- metric_value.
- unit.
- iteration_count.
- statistical_summary.
- created_at.

## 8.9 Report

Represents a generated report.

Important fields:

- id.
- project_id.
- scan_id.
- report_type.
- storage_reference.
- generated_at.
- generated_by.

## 8.10 DetectionRule

Represents a scanner detection rule.

Rules may initially be maintained as version-controlled package definitions rather than database records.

The system should retain the rule ID and rule version associated with each finding.

---

# 9. API Requirements

The backend will expose a versioned REST API.

Initial prefix:

`/api/v1`

The exact request and response schemas will be specified during M3.

## 9.1 Authentication

- POST `/auth/register`
- POST `/auth/login`
- POST `/auth/logout`
- GET `/auth/me`

## 9.2 Projects

- POST `/projects`
- GET `/projects`
- GET `/projects/{project_id}`
- PATCH `/projects/{project_id}`
- DELETE `/projects/{project_id}`

## 9.3 Uploads and Scans

- POST `/projects/{project_id}/uploads`
- POST `/projects/{project_id}/scans`
- GET `/projects/{project_id}/scans`
- GET `/scans/{scan_id}`
- GET `/scans/{scan_id}/findings`

## 9.4 Findings and Assessments

- GET `/findings/{finding_id}`
- GET `/findings/{finding_id}/assessment`
- GET `/projects/{project_id}/assessments`

## 9.5 Benchmarks

- GET `/benchmarks/algorithms`
- POST `/benchmarks/runs`
- GET `/benchmarks/runs`
- GET `/benchmarks/runs/{run_id}`
- GET `/benchmarks/runs/{run_id}/results`

## 9.6 Reports

- POST `/projects/{project_id}/reports`
- GET `/projects/{project_id}/reports`
- GET `/reports/{report_id}`

Every endpoint must have:

- Request validation.
- Response schemas.
- Appropriate authorization.
- Consistent error handling.
- Documented status codes.
- Tests.

---

# 10. Scan Processing Workflow

The intended scan lifecycle is:

1. User creates a project.
2. User uploads a ZIP archive.
3. Backend validates the archive.
4. Backend stores the archive temporarily or in approved storage.
5. Backend creates a scan record.
6. A database-backed job is created.
7. Worker claims the job.
8. Worker extracts the archive into an isolated workspace.
9. Scanner discovers supported files.
10. Scanner executes detection rules.
11. Scanner produces normalized findings.
12. Assessment engine evaluates the findings.
13. Backend persists the results.
14. Scan status changes to completed.
15. User views the scan results in the dashboard.
16. User can generate a report.

On failure:

- Record a meaningful error.
- Preserve a valid scan status.
- Clean up temporary files.
- Apply documented retry rules.
- Avoid duplicating persisted findings during retries.

The system must define transaction boundaries and idempotency behavior before implementing the worker.

---

# 11. Security and Threat Model

## 11.1 Assets to Protect

- User credentials.
- Uploaded source code.
- Cryptographic configuration.
- Private keys and certificates.
- Project metadata.
- Scan findings.
- Reports.
- Database credentials.
- Authentication tokens.

## 11.2 Trust Boundaries

The system must treat the following as untrusted:

- Uploaded archives.
- Source code.
- Configuration files.
- Filenames.
- Archive metadata.
- User-provided project metadata.
- External dependency information.
- Any future repository integration.

## 11.3 Primary Threats

- ZIP path traversal.
- Malicious archive contents.
- Resource exhaustion.
- Parser vulnerabilities.
- Unauthorized project access.
- Broken object-level authorization.
- Sensitive data exposure.
- Secret leakage through logs or findings.
- SQL injection.
- Authentication abuse.
- Worker privilege escalation.
- Cross-project data access.
- Unsafe report generation.
- Insecure temporary-file handling.

## 11.4 Required Controls

- Strict upload validation.
- Archive extraction safeguards.
- File and resource limits.
- Safe parser behavior.
- No execution of uploaded code.
- Authentication and authorization.
- Parameterized database operations.
- Secure password hashing.
- Secret management.
- Safe logging.
- Isolated worker execution.
- Data deletion controls.
- Dependency scanning.
- Security-focused automated tests.

## 11.5 Privacy and Data Retention

CipherScope must document:

- What uploaded data is retained.
- How long temporary archives are retained.
- Whether source code is retained after scanning.
- How users delete projects and reports.
- What information appears in generated reports.
- What data is stored in application logs.

The default design should minimize retention of uploaded source archives.

---

# 12. Testing Strategy

Testing is mandatory at every milestone.

## 12.1 Unit Tests

Test individual:

- Detection rules.
- Parsers.
- Normalization logic.
- Assessment rules.
- Recommendation rules.
- Benchmark calculations.
- Validation functions.

## 12.2 Integration Tests

Test interactions between:

- Scanner and assessment engine.
- Backend and database.
- Upload pipeline and worker.
- Worker and scanner.
- Assessment engine and persistence.
- Backend and frontend API contracts.

## 12.3 Security Tests

Test:

- ZIP path traversal.
- Symlink handling.
- Oversized archives.
- Excessive file counts.
- Malformed archives.
- Binary files.
- Secret redaction.
- Unauthorized access.
- Cross-project access.
- Invalid tokens.
- Resource limits.
- Malformed source files.

## 12.4 Scanner-Specific Tests

Every detection rule must have:

- Positive fixtures.
- Negative fixtures.
- Multiple-occurrence cases where applicable.
- Correct source attribution.
- Alias handling where supported.
- False-positive considerations.

The scanner must also test:

- Malformed files.
- Unsupported files.
- Encoding errors.
- Large files.
- Duplicate elimination.
- Deterministic output.
- Correct line numbers.
- Safe path handling.

## 12.5 End-to-End Tests

The complete user journey must be tested:

- Register.
- Log in.
- Create a project.
- Upload a source archive.
- Start a scan.
- Track scan progress.
- View findings.
- View assessments.
- View recommendations.
- Run a benchmark.
- Generate a report.

## 12.6 Quality Gates

No milestone is complete until:

- Tests pass.
- Linting passes.
- Type checks pass where applicable.
- Security requirements are tested.
- Documentation is updated.
- Known limitations are recorded.
- Acceptance criteria are verified.

Tests must never be weakened simply to make a build pass.

Do not claim a test passed unless it was actually executed and its result verified.

---

# 13. Development Milestones and Acceptance Criteria

## M1: Cryptographic Scanner Engine

**Objective:** Build an independently usable cryptographic discovery package.

Deliverables:

- `specs/001-scanner-engine/spec.md`
- `specs/001-scanner-engine/plan.md`
- `specs/001-scanner-engine/tasks.md`
- Scanner architecture documentation.
- Detection rule definitions.
- Python analyzer.
- JavaScript/TypeScript analyzer.
- Configuration analyzers.
- Normalized finding schema.
- Test fixtures.
- CLI or Python API.
- Installation and usage documentation.

Acceptance criteria:

- Package installs independently.
- Scanner works without FastAPI or PostgreSQL.
- Supported file formats are handled.
- Positive and negative fixtures exist for every implemented rule.
- Findings include correct source locations where applicable.
- Confidence levels are meaningful.
- Malformed files do not crash entire scans.
- Security requirements are tested.
- Output is deterministic.
- Documentation is complete.
- All required quality checks pass.

M2 must not begin until M1 passes acceptance criteria.

## M2: PQC Assessment and Recommendation Engine

**Objective:** Turn scanner findings into contextual post-quantum assessments.

Deliverables:

- Assessment package.
- Cryptographic classification registry.
- Quantum threat model documentation.
- NIST standards reference data.
- Assessment rules.
- Risk-priority logic.
- Recommendation engine.
- Unit and integration tests.

Acceptance criteria:

- Assessment consumes the normalized scanner output.
- RSA and ECC are classified appropriately.
- Symmetric encryption is distinguished from public-key cryptography.
- Hashing is distinguished from encryption and signatures.
- HMAC is not incorrectly treated as RSA/ECC.
- ML-KEM is recommended for relevant key-establishment use cases.
- ML-DSA and SLH-DSA are treated as signature schemes.
- Assessment explanations are traceable to rules and references.
- Uncertainty is represented explicitly.
- All quality checks pass.

## M3: Backend Platform

**Objective:** Build the application backend and persistent processing infrastructure.

Deliverables:

- FastAPI application.
- PostgreSQL integration.
- SQLAlchemy models.
- Alembic migrations.
- Authentication.
- Project management.
- Upload validation.
- Scan APIs.
- Database-backed worker.
- Scan lifecycle management.
- Finding and assessment persistence.
- Report generation foundation.
- API documentation.
- Integration tests.

Acceptance criteria:

- Users can authenticate.
- Users can manage their own projects.
- Users can upload supported archives safely.
- Scan jobs execute asynchronously.
- Scanner and assessment packages integrate correctly.
- Findings are persisted.
- Scan status is reliable.
- Authorization prevents cross-user access.
- Failures are handled safely.
- Integration tests pass.

## M4: Cryptographic Benchmark Engine

**Objective:** Implement controlled and reproducible cryptographic comparisons.

Deliverables:

- Benchmark package.
- Supported algorithm registry.
- Benchmark execution interface.
- Measurement collection.
- Statistical summaries.
- Environment metadata.
- Benchmark persistence integration.
- Benchmark tests.
- Methodology documentation.

Acceptance criteria:

- Supported algorithms execute through documented implementations.
- Operations are measured correctly.
- Multiple iterations are supported.
- Environment metadata is recorded.
- Measurements include appropriate units.
- Results are reproducible within documented limitations.
- No unsupported performance or security claims are made.
- Benchmark execution does not block normal API requests.

## M5: Frontend Platform

**Objective:** Build the developer-facing CipherScope interface.

Deliverables:

- Next.js application.
- Authentication screens.
- Dashboard.
- Project management interface.
- Upload interface.
- Scan history.
- Scan progress interface.
- Findings interface.
- Assessment and recommendation views.
- Benchmark interface.
- Report interface.
- Frontend tests.

Acceptance criteria:

- Users can complete the core application workflow.
- API integration is correct.
- Loading, empty, success, and error states exist.
- Protected screens enforce appropriate access.
- Findings are understandable.
- Assessment uncertainty is visible.
- Benchmark results are clearly qualified.
- The application is responsive and accessible.
- Frontend quality checks pass.

## M6: Production Readiness

**Objective:** Prepare CipherScope for secure deployment and public use.

Deliverables:

- Dockerfiles.
- Docker Compose configuration.
- Production environment configuration.
- GitHub Actions CI.
- Database backup strategy.
- Deployment documentation.
- Logging and observability.
- Worker isolation and resource limits.
- Security hardening.
- Dependency and container scanning.
- Operational documentation.
- Final architecture documentation.

Acceptance criteria:

- Application can be deployed through documented procedures.
- Secrets are not committed to source control.
- Database migrations work in deployment.
- Workers operate with restricted permissions.
- Health checks are available.
- Logs are useful and sanitized.
- Backup and recovery procedures are documented.
- Security checks pass.
- Deployment is reproducible.

---

# 14. Explicitly Excluded from the Initial MVP

To prevent scope creep, the following are not part of the initial MVP:

- GitHub OAuth integration.
- Automatic repository synchronization.
- Continuous repository monitoring.
- CI/CD integrations.
- Enterprise team management.
- Organization-level billing.
- Subscription management.
- Automated source-code modification.
- Automated key rotation.
- Production traffic interception.
- Live TLS inspection.
- Blockchain wallet migration.
- Cloud infrastructure discovery.
- AI-generated security verdicts.
- Automatic cryptographic replacement.

These may be considered in future versions after the core product has demonstrated value.

---

# 15. Future Roadmap

Potential future capabilities include:

1. GitHub repository integration.
2. GitHub Actions security checks.
3. CI/CD cryptographic readiness gates.
4. Dependency and transitive-library analysis.
5. Additional programming language support.
6. SBOM integration.
7. Certificate inventory.
8. TLS endpoint assessment.
9. Cloud infrastructure cryptographic discovery.
10. Historical cryptographic posture comparison.
11. Team and organization workspaces.
12. Enterprise reporting.
13. Policy-based cryptographic governance.
14. Migration progress tracking.
15. Hybrid classical/PQC deployment analysis.
16. Additional protocol and cryptographic ecosystem support.

These are roadmap candidates, not commitments for the initial release.

---

# 16. Engineering Principles

Every implementation decision must follow these principles.

## 16.1 Correctness Over Feature Count

A smaller, technically correct scanner is more valuable than a large scanner producing misleading findings.

## 16.2 Explicit Evidence

Every finding must have a traceable detection rule and supporting evidence.

## 16.3 Separation of Responsibilities

Discovery, assessment, recommendations, persistence, benchmarking, and presentation must have clear boundaries.

## 16.4 Secure by Design

Uploaded source code and configuration files are untrusted input.

Security controls must be designed into the architecture from the beginning.

## 16.5 Reproducibility

Scans and benchmarks should record versions and relevant execution metadata.

## 16.6 Explainability

Developers must understand why a finding exists and how a recommendation was generated.

## 16.7 Incremental Development

Implement and verify one milestone at a time.

Do not build future modules prematurely.

## 16.8 Learn While Building

The developer must understand the technologies and security concepts used in the implementation.

Every milestone should include:

- Learning objectives.
- Concept explanations.
- Architecture explanations.
- Implementation tasks.
- Testing exercises.
- Code review.
- Review questions.
- Further reading.

The goal is not merely to produce a functioning application. The goal is to develop the engineering competence required to design, explain, maintain, and extend it.

---

# 17. Documentation Requirements

The repository must maintain:

- Master product specification.
- Individual milestone specifications.
- Architecture documentation.
- Architecture decision records.
- API documentation.
- Scanner rule documentation.
- Assessment methodology.
- Benchmark methodology.
- Security and threat model.
- Installation instructions.
- Local development instructions.
- Deployment documentation.
- Known limitations.
- Changelog.

Every significant architectural change must be documented.

Every implemented milestone must update its corresponding specification and task tracker.

---

# 18. Definition of Done

A feature is not complete merely because code has been written.

A feature is considered complete only when:

1. Requirements are documented.
2. Implementation is complete.
3. Relevant automated tests exist.
4. Tests have actually passed.
5. Security implications have been considered.
6. Error handling is implemented.
7. Documentation is updated.
8. Code quality checks pass.
9. Known limitations are documented.
10. The implementation has been reviewed against its acceptance criteria.

A milestone is complete only when all its mandatory acceptance criteria are satisfied.

Incomplete work must remain marked as incomplete.

---

# 19. Initial Execution Plan

The project begins with M1.

Before implementation:

1. Establish the repository.
2. Create the master specification.
3. Study the cryptographic fundamentals required for scanner design.
4. Create the M1 specification.
5. Define the scanner's normalized output contract.
6. Define the first set of detection rules.
7. Design positive and negative fixtures.
8. Implement the scanner incrementally.
9. Run the full test suite.
10. Review the scanner against its security requirements.
11. Complete M1 acceptance testing.

The first scanner release should prioritize correctness, traceability, and safe handling of untrusted files over the number of algorithms detected.

---

# 20. Final Product Definition

CipherScope will be a developer-focused cryptographic discovery and post-quantum readiness platform.

Its central workflow is:

**Discover → Understand → Assess → Benchmark → Plan → Report**

- **Discover:** Identify cryptographic usage in application source code and configuration.
- **Understand:** Explain what was detected and how it is being used.
- **Assess:** Evaluate its post-quantum security implications.
- **Benchmark:** Compare supported cryptographic implementations.
- **Plan:** Provide contextual migration recommendations.
- **Report:** Produce structured technical reports for engineering decisions.

The product must prioritize technical accuracy, security, transparency, and practical engineering value.

**The objective is to build a platform that developers can trust to explain what cryptography exists in their applications, what its limitations are, and what they should investigate next.**