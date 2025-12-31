# Product Guidelines

## Documentation & Reporting Style
*   **Technical Precision:** All project documentation and generated reports must use precise technical terminology. Avoid ambiguity; favor structured data (JSON/YAML) alongside clear prose.
*   **Evidence-Based Objectivity:** Every security finding or validation result must be supported by direct evidence (logs, network captures, screenshots). Reports should link directly to the relevant artifacts in the audit trail.
*   **Actionability:** Prioritize "how-to" information. Reports must provide clear, step-by-step instructions for reproducing findings and specific recommendations for defensive remediation.

## Security Finding Prioritization
*   **Impact-Driven:** Categorize and prioritize findings primarily by their potential impact on the confidentiality, integrity, and availability of the target system.
*   **Remediation Efficiency:** Highlight vulnerabilities that have high defensive ROI—those where a significant security gain can be achieved with relatively low effort or configuration changes.

## Engineering Principles
*   **Strict Modularity:** Maintain clean boundaries between the Python supervisor, Rust sub-agents, and the Node.js dashboard. Communication between components must follow well-defined API/protocol specifications.
*   **Safety-First Defaults:** All testing and assessment modules must operate in a "Safe Mode" by default. Any action that carries a risk of service disruption must requires an explicit configuration override and user confirmation.
*   **Verification Through Testing:** Every new assessment playbook or core feature must be accompanied by integration tests that validate its behavior within the standard Docker-based testing environment.

## User Interface & Experience
*   **Information Density:** The dashboard should prioritize high-fidelity data over aesthetic flourishes. Use clean tables, searchable logs, and clear data visualizations to facilitate rapid analysis of assessment sessions.
*   **Semantic Color-Coding:** Employ a standard Red/Amber/Green (RAG) status system to provide immediate visual feedback on validation results (e.g., Red for confirmed high-impact vulnerabilities, Green for verified defensive controls).
