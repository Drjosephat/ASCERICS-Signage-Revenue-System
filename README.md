# ASCERICS Signage Revenue Management System

**Digital signage assessment, billing, and enforcement workflow for local-government revenue operations in Tanzania.**

[ASCERICS LIMITED website](https://ascerics.com) · [Source repository](https://github.com/Drjosephat/ASCERICS-Signage-Revenue-System)

## Overview

The **ASCERICS Signage Revenue Management System** is a web-based application designed to support the identification, documentation, measurement, assessment, and billing of advertising signage and branded vehicles. It brings field evidence and revenue-administration records into one workflow, with particular attention to use by municipal field agents and supervisors.

The project sits within the wider service context of **ASCERICS LIMITED**, a Tanzania-based provider whose website describes revenue-collection services alongside other corporate and operational services. **This repository contains the signage management application, not the entire ASCERICS corporate website or its full service portfolio.**

> **Project status:** Initial source-code release. Production deployment, external integrations, and statutory applicability must be independently verified for the intended council or organization.

## Key capabilities

- **Field-agent portal:** Agent sign-in and role-aware access to field capture and personal work summaries.
- **Signage and vehicle records:** Building/rooftop signs and branded vehicles, including vehicle registration details where applicable.
- **Guided image capture:** Mobile camera workflow, orientation/tilt guidance, photo evidence, and four-corner selection for measurement requests.
- **Measurement and assessment:** Dimensions in feet, quantity, number of sides, illuminated/unlit tariff categories, and manual tape-measure override.
- **Location capture:** Device GPS coordinates and a descriptive street or building location.
- **Customer dossiers:** Draft business/customer details and multiple signage items grouped into a consolidated bill.
- **Demand-notice documents:** Itemized PDF notices with a photographic evidence appendix and payment guidance.
- **Notification and follow-up components:** Code modules for notification services and escalation workflows.
- **Agent dashboard:** View of issued notices and billed totals.

Some workflows depend on backend configuration, permitted device capabilities, available third-party services, and applicable local policy. AI-assisted extraction, SMS delivery, and payment-system connections should be tested in the target environment before operational use.

## Technology and project structure

The repository includes Python backend modules, HTML/JavaScript portals, SQL schema, and Docker configuration.

```text
agent/                    Field-agent web portal
  index.html
  tanzania_locations.js
dashboard/                Administrative dashboard
  index.html
assets/                   Brand and document assets
main.py                   Application entry-point module
auth.py                   Authentication module
database.py               Database module
measurement_engine.py     Signage measurement logic
ai_vision.py              Image analysis module
pdf_generator.py          PDF document generation
notification_service.py   Notification module
escalation_worker.py      Follow-up/escalation module
id_verification.py        Identity validation module
schema.sql                Database schema
requirements.txt          Python dependencies
Dockerfile                Container build definition
docker-compose.yml        Container orchestration definition
```

Other included utilities and assets support calibration and field activities. The directory descriptions reflect the supplied project structure; consult each module for its exact implementation.

## Typical workflow

1. An authorized agent signs in.
2. The agent selects or creates a taxpayer/business dossier.
3. A sign or branded vehicle is photographed and its location recorded.
4. Dimensions and tariff inputs are reviewed, using manual verification when necessary.
5. One or more items are added to the customer bill.
6. The consolidated assessment is submitted for notice generation.
7. Authorized staff review records and follow up using the dashboard and related workflows.

## Local development

**Prerequisites:** Python, an environment suitable for the dependencies in `requirements.txt`, and any database or external services required by the application. Docker configuration is also included as an alternative starting point.

1. Clone the repository:

   ```bash
   git clone https://github.com/Drjosephat/ASCERICS-Signage-Revenue-System.git
   cd ASCERICS-Signage-Revenue-System
   ```

2. Create a Python virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   ```

   **Windows PowerShell:**

   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Review `main.py`, `database.py`, `docker-compose.yml`, and the authentication/notification modules to supply the required local configuration, database, credentials, and service settings.

4. Start the application using the entry point and deployment method defined by your configured backend. **No universal start command is asserted here** until the deployed server interface and environment settings are documented.

> Do not commit secrets or taxpayer data. Keep credentials in environment variables or a secure secret manager. Generated `uploads/` and `notices/` files are intentionally excluded from version control.

## Security and responsible use

- Restrict repository and system access to authorized users.
- Never put API keys, SMS credentials, local databases, client identities, uploaded photographs, or generated notices in source control.
- Apply appropriate access controls, encryption, backups, data-retention policies, and audit practices for real operational records.
- Validate measurement outputs, billing rules, payment instructions, notice wording, and any legal references with the responsible institution before production use.
- The presence of a council name, emblem, or payment guidance in application templates **does not by itself establish official authorization or endorsement**.

## Website and scope

- **Corporate website:** https://ascerics.com
- **This source-code project:** https://github.com/Drjosephat/ASCERICS-Signage-Revenue-System

ASCERICS LIMITED's public website describes broader corporate services, including levy and revenue collection. This GitHub repository focuses specifically on the signage revenue-management software.

## Contributions and licensing

This repository is maintained as a project source archive. Contact the repository owner before proposing deployment, integration, or reuse in sensitive revenue workflows.

**License:** No open-source license has been declared in this repository. Do not assume reuse or redistribution permission without authorization from the rights holder.

---

*ASCERICS Signage Revenue Management System | Tanzania*
