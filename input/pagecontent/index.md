This guide is the **contract** between eRegister and the CDU prescription repository. It sets out the exact shape of a prescription message, the codes it may carry and the status values the CDU sends back. The HAPI FHIR repository validates every incoming message against these profiles and rejects any that break them.

<div class="dragon">
<p><b>Draft {{site.data.fhir.version}}.</b> Several identifiers and code lists are placeholders until the owners listed under <a href="#open-decisions">Open decisions</a> agree them. Build against them now, but expect them to change before version 1.0.</p>
</div>

### What a prescription carries

One prescription is sent as three resources in a single transaction. See the [Exchange workflow](exchange.html).

| Resource | Profile | What it holds |
|---|---|---|
| Patient | [Bonolo Patient](StructureDefinition-bonolo-patient.html) | Name, eRegister ID (mandatory), and the national, HIV programme and client registry IDs and phone numbers when known |
| MedicationRequest | [Bonolo CDU Medication Request](StructureDefinition-bonolo-medication-request.html) | Order UUID, prescriber's name, regimen code, supply duration, pickup point, requested pickup date, originating facility, and optionally the next clinical visit date and the visit (Encounter) |
| Task | [CDU Fulfilment Task](StructureDefinition-cdu-fulfilment-task.html) | The work item the CDU claims, and the status the facility reads back |

MedicationRequest carries four extensions, because FHIR has no standard field for them:
- [Pickup Point](StructureDefinition-pickup-point.html)
- [Requested Pickup Date](StructureDefinition-requested-pickup-date.html)
- [Originating Facility](StructureDefinition-originating-facility.html)
- [Next Clinical Visit Date](StructureDefinition-next-clinical-visit-date.html)

The CDU also reads some of the **visit form answers** eRegister sends separately (visit type, follow-up date, allergies) and the patient's **latest viral load**. The Exchange workflow page lists the codes it reads.

The full list of profiles, code systems, value sets and examples is on the [Artifacts](artifacts.html) page.

### How to read a profile page

- **Cardinality** says how many times a field may appear: `0..1` optional, `1..1` mandatory, `0..*` optional and repeating, `0..0` forbidden.
- **MustSupport** (the red **S** flag) means the receiver must be able to store and handle the field, even when a given message leaves it out.
- **Binding**: `required` means only codes from the value set are allowed. `extensible` means use a code from the value set if one fits.
- The **Key Elements** tab shows only what this guide constrains. **Differential** shows only what changed from base FHIR. **Snapshot** shows the whole resource.

### Identifiers and URLs

FHIR compares system URLs character for character, so a one-letter difference makes a search return nothing, without an error. Copy them from [NAMING.md](https://github.com/Bonolo-Health-CDU/bonolo-cdu-fhir-ig/blob/main/NAMING.md) and never retype them. In short:

- Definitions live under `http://fhir.health.gov.ls/bonolo-cdu`.
- Identifier systems live under `http://fhir.health.gov.ls/sid/`. Examples are `.../sid/eregister-id` and `.../sid/eregister-order-uuid`.
- Facility and pickup-point records have IDs formed from their codes: `Organization/{DHIS2 org unit code}` and `Location/pup-{Collect & Go reference}`.

### Open decisions

| # | Topic | Status |
|---|---|---|
| 1 | Canonical URL and the `http://fhir.health.gov.ls/sid/...` identifier systems | **Identifier systems agreed** (November 2026). Canonical URL pending MoH ICT confirmation of the domain |
| 2 | Regimen list: 24 national codes. Pending: `5h` (listed as two regimens), `TDF/3TC/ATV/r` (no code), `1f` (removed in 0.3.0; still prescribed?), and the `4j` / eRegister `1j` mapping | Open: MoH Pharmacy Directorate, eRegister team |
| 3 | Prescription carries a **regimen code**, not discrete drugs | **Agreed for now** |
| 4 | Pickup point is a `Location` referenced by code | Open: needs a coded pickup-point registry |
| 5 | Mandatory field set on MedicationRequest | Open: reconcile with architecture document §8 |
| 6 | Viral load: the CDU needs the latest result and its collection date | **Agreed** (November 2026): the CDU reads eRegister's latest "Viral Load Result" answer (>=20, <20 or Undetectable) and its blood drawn date. HIV diagnosis date stays excluded |
| 7 | Allergies | **Agreed:** read from the visit form answers ("Any known drug allergies", "If yes, please specify") |
| 8 | The CDU's Organization record | **Agreed:** `Organization/1-LESOTHO-CDU` |
| 9 | What was dispensed | **Planned for 0.5.0:** the CDU publishes a MedicationDispense per product. eRegister only needs the status for this integration |
| 10 | Visit type answer codes: eRegister's codes for Revisit and Restarted | Open: eRegister team |
| 11 | Requested pickup date: eRegister sends the prescription date | Open: eRegister team |
| 12 | Whether eRegister concept codes are the same on every facility's eRegister | **Agreed** (eRegister team, November 2026): the same on every facility |
| 13 | Patient phone number | **Agreed:** optional. When it's missing, the CDU calls the facility |

### Changing the contract

The source is FHIR Shorthand in [GitHub](https://github.com/Bonolo-Health-CDU/bonolo-cdu-fhir-ig). Any change goes through a pull request reviewed by one person from eRegister and one from the CDU, and bumps the version. All examples are synthetic. Never add real patient data.

### Related repositories

| Repository | What it holds |
|---|---|
| [bonolo-cdu-fhir-ig](https://github.com/Bonolo-Health-CDU/bonolo-cdu-fhir-ig) | The source of this guide |
| [bonolo-health-eregister-automation](https://github.com/Bonolo-Health-CDU/bonolo-health-eregister-automation) | The prescription repository that enforces this contract (HAPI FHIR behind OpenHIM, with Keycloak and an admin portal), and a Postman collection that runs every exchange end to end |
| [bahmni-docker](https://github.com/Bonolo-Health-CDU/bahmni-docker) | The CDU in Odoo. Its `cdu_eregister` module is the CDU side of this exchange. |
