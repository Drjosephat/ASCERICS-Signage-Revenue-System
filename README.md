# ASCERICS Signage Revenue Management System

**Digital signage assessment, billing, and enforcement workflow for local-government revenue operations in Tanzania.**

🌐 **Live project:** [mabango.ascerics.com](https://mabango.ascerics.com)  
🏢 **Corporate website:** [ascerics.com](https://ascerics.com)  
💻 **Source repository:** [ASCERICS Signage Revenue Management System](https://github.com/Drjosephat/ASCERICS-Signage-Revenue-System)

## Overview

The **ASCERICS Signage Revenue Management System** is a web-based application designed to support the identification, documentation, measurement, assessment, and billing of advertising signage and branded vehicles. It brings field evidence and revenue-administration records into one workflow, with particular attention to municipal field agents and supervisors.

This software is a dedicated signage-management project. It is distinct from the broader portfolio of ASCERICS LIMITED, whose corporate website describes revenue-collection services alongside other business solutions.

## Live application

**Project website:** https://mabango.ascerics.com

The project website is the dedicated address supplied by the project owner. Access to operational functions may require authorized credentials. The live deployment and integrations have not been independently tested as part of this README.

## Key capabilities

- **Field-agent portal:** Agent sign-in and role-aware access to field capture and personal work summaries.
- **Signage and vehicle records:** Building and rooftop signs and branded vehicles, including registration details where applicable.
- **Guided image capture:** Mobile camera workflow, orientation and tilt guidance, photo evidence, and four-corner selection for measurement requests.
- **Measurement and assessment:** Dimensions in feet, quantity, number of sides, illuminated and unlit tariff categories, and manual tape-measure override.
- **Location capture:** Device GPS coordinates and descriptive street or building location.
- **Customer dossiers:** Draft business details and multiple signage items grouped into a consolidated bill.
- **Demand-notice documents:** Itemized PDF notices with a photographic evidence appendix and payment guidance.
- **Notification and follow-up components:** Modules for notifications and escalation workflows.
- **Agent dashboard:** Issued-notice records and billed totals.

AI-assisted extraction, SMS delivery, and payment-system workflows depend on configuration and external services and should be tested in the intended environment.

## Technology and project structure

The repository includes Python backend modules, HTML and JavaScript interfaces, an SQL schema, and Docker configuration.

```text
agent/                    Field-agent web portal
  index.html
  tanzania_locations.js
dashboard/                Administrative dashboard
  index.html
assets/                   Document and brand assets
main.py                   Application entry-point module
auth.py                   Authentication module
database.py               Database module
measurement_engine.py     Signage measurement logic
ai_vision.py              Image analysis module
pdf_generator.py          PDF generation
notification_service.py   Notification module
escalation_worker.py      Follow-up/escalation module
id_verification.py        Identity verification module
schema.sql                Database schema
requirements.txt          Python dependencies
Dockerfile                Container build definition
docker-compose.yml        Container orchestration definition
```

Other included utilities and assets support calibration and field activities. Refer to each module for implementation details.

## Typical workflow

1. An authorized agent signs in.
2. The agent selects or creates a business/taxpayer dossier.
3. A sign or branded vehicle is photographed and its location recorded.
4. Dimensions and tariff inputs are reviewed, using manual verification where necessary.
5. One or more items are added to a consolidated customer bill.
6. The assessment is submitted for notice generation.
7. Authorized staff review records and conduct appropriate follow-up.

## Local development

**Prerequisites:** Python, dependencies from `requirements.txt`, and any database or external services required by the application. Docker configuration is provided as an alternative starting point.

1. Clone the repository:

   ```bash
   git clone https://github.com/Drjosephat/ASCERICS-Signage-Revenue-System.git
   cd ASCERICS-Signage-Revenue-System
   ```

2. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

3. On Windows PowerShell, activate the environment and install dependencies:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

4. Review `main.py`, `database.py`, `docker-compose.yml`, and the authentication and notification modules to configure the required database, credentials, and external services.

5. Start the application with the server entry point and deployment method used by your configured backend. No universal startup command is specified until the deployment settings are documented.

## Security and responsible use

- Restrict repository and system access to authorized users.
- Never commit API keys, SMS credentials, local taxpayer databases, identity documents, evidence photographs, or generated notices.
- Keep secrets in environment variables or a secure secrets manager.
- Generated `uploads/` and `notices/` folders are intentionally excluded from version control.
- Apply appropriate authentication, authorization, backup, audit, and data-retention practices.
- Independently validate measurement results, tariff rules, notice text, and payment instructions before operational use.
- The use of council names or emblems in templates does not by itself establish government authorization or endorsement.

## Links

- **Live signage system:** https://mabango.ascerics.com
- **Corporate website:** https://ascerics.com
- **GitHub repository:** https://github.com/Drjosephat/ASCERICS-Signage-Revenue-System

## Contributions and licensing

For proposed modifications, reach out to the repository owner. Do not assume reuse or redistribution rights: no open-source license has been declared in this repository.

---

*ASCERICS Signage Revenue Management System | Tanzania*
