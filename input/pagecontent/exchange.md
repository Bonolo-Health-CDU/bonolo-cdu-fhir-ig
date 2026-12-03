Each prescription has one [CDU Fulfilment Task](StructureDefinition-cdu-fulfilment-task.html). The Task carries the CDU's progress in two fields:
- `Task.status` holds the FHIR lifecycle.
- `Task.businessStatus` holds what the facility sees.

The CDU writes both fields, and eRegister reads them back to update itself. All traffic goes through OpenHIM to the HAPI FHIR repository.

```
eRegister ──INT-01: POST transaction Bundle──────▶ OpenHIM ──▶ HAPI repository
   Patient, MedicationRequest, Task (requested)                  │ validates against
          ──then: the visit's Encounter and form Observations ───┤ these profiles
CDU Odoo  ──INT-02: GET Task?owner=…&status=requested ──────────┤ claims: accepted / received
          ──INT-03: updates the Task as the parcel moves ───────┤ … completed / collected
                                                                 │
eRegister ──INT-03 read back: GET Task?identifier=…,… ──────────┘ updates its own records
```

### The lifecycle when there are no issues

| Step | Who | `Task.status` | `Task.businessStatus` |
|---|---|---|---|
| [INT-01](#int-01-eregister-publishes-a-prescription): prescription published | eRegister | `requested` | none |
| [INT-02](#int-02-the-cdu-claims-the-work): claimed by the CDU | CDU | `accepted` | `received` |
| [INT-03](#int-03-the-cdu-publishes-progress): in production (batching, picking, dispensing, bagging and QA, boxing) | CDU | `in-progress` | `in-preparation` |
| Packed, waiting for the delivery run | CDU | `in-progress` | `ready-for-dispatch` |
| Handed to Collect & Go | CDU | `in-progress` | `dispatched` |
| **Collected by the patient** (confirmed by Collect & Go) | CDU | **`completed`** | **`collected`** |
| [Read back](#int-03-read-back-eregister-updates-itself) | eRegister | | |

eRegister reads the Task at every step, not only at the end, so the facility can see where its prescription is.

### Other outcomes

| Outcome | `Task.status` | `Task.businessStatus` | What happens next |
|---|---|---|---|
| Query | `on-hold` | `query-raised` | The CDU contacts the patient to resolve a detail. |
| Returned to facility | `rejected` | `returned-to-facility` | `statusReason` says why. The facility amends the MedicationRequest and sets the Task back to `requested`. |
| Returned uncollected | `failed` | `uncollected-returned` | Final. Collect & Go confirmed the parcel is back at the CDU. |
| Cancelled by the CDU | `cancelled` | `cancelled` | Final. |
| Cancelled by eRegister | `cancelled` | | eRegister cancels the MedicationRequest and the Task. The CDU stops if production hasn't started; otherwise a CDU administrator decides. |

### INT-01: eRegister publishes a prescription

The eRegister module sends one **transaction Bundle** per prescription. Either every entry is saved or none is.

| Entry | Request |
|---|---|
| Patient | `POST`, `ifNoneExist=identifier=http://fhir.health.gov.ls/sid/eregister-id\|{eRegister ID}` |
| MedicationRequest | `POST`, `ifNoneExist=identifier=http://fhir.health.gov.ls/sid/eregister-order-uuid\|{order UUID}` |
| Task | `POST`, `ifNoneExist=identifier=http://fhir.health.gov.ls/sid/cdu-fulfilment-task\|{order UUID}` |

- Each entry has a `urn:uuid:` **fullUrl**, so entries can reference each other before the server assigns real IDs. The server rewrites those references.
- **`ifNoneExist`** creates a record only if none with that identifier exists yet. A facility that re-sends after an outage therefore cannot create duplicates, and a patient already on the server is reused.
- **Leave out `id`** on the resources in the bundle. The server assigns IDs.
- Every reference to a resource carries a `reference`: a `urn:uuid`, or `Organization/{code}` and `Location/pup-{code}` for facilities and pickup points. A `display` alone is not accepted. The one exception is the prescriber: `MedicationRequest.requester.display` holds the prescriber's name, which the CDU prints on dispensing labels.
- The Task's identifier value is the **same UUID** as the prescription's order identifier, so there is exactly one Task per order.
- The Task starts as `status = requested`, with `requester` set to the originating facility and `owner` set to the CDU, `Organization/1-LESOTHO-CDU`.
- **Recommended:** set `MedicationRequest.encounter` to the consultation Encounter. The CDU then finds the visit form answers directly (see below).

Example: [INT-01 prescription publication](Bundle-ExamplePublicationBundle.html).

#### Visit form answers

eRegister also sends the visit itself: an Encounter and the answers on its forms as Observations, each linked to the Encounter (`Observation.encounter`). They are not part of the prescription bundle and have no Bonolo profile, because the repository also holds other data, such as lab results. The CDU reads these answers:

| Answer | Observation code | Value | CDU field |
|---|---|---|---|
| Type of Visit | eRegister `b852cc59-30d0-4ac4-b793-778cb36f2922` | `valueCodeableConcept`: New `c20d29b8-10ae-4503-acc5-616f9360ddd0`; Revisit and Restarted: codes to be confirmed | New or Revisit |
| ART, Follow-up date | CIEL `5096` (also eRegister `88489023-783b-4021-b7a9-05ca9877bf67`, SNOMED CT `406543005`) | `valueDateTime` | Next clinical appointment date, unless the prescription carries the Next Clinical Visit Date extension |
| Any known drug allergies | eRegister `0ddc8607-586a-4beb-bd78-c22f45a08054` | `valueCodeableConcept`: Yes `a2065636-5326-40f5-aed6-0cc2cca81ccc`, No `b497171e-0410-4d8d-bbd4-7e1a8f8b504e` | Has allergies |
| If yes, please specify | eRegister `9e29ee3b-c125-457e-b333-0461db54079a` | `valueString` | Allergies |
| Pick-up District | eRegister `79186178-1fed-4645-9d12-bfac0956ac56` | `valueCodeableConcept` | E-locker district, when the pickup point doesn't give it |

eRegister codes are in the system `http://health.gov.ls/fhir/CodeSystem/eregister-concept`; CIEL codes in `https://openconceptlab.org/orgs/CIEL/sources/CIEL`. The answers are grouped under the "Bonolo Health" form Observation (`887d6e74-5bda-4dbc-b011-8debcf16abcf`, `hasMember`).

**Matching answers to a prescription.** The CDU looks for the answers on `MedicationRequest.encounter` when it is set. Otherwise it uses the patient's consultation Encounter whose `period.start` equals the prescription's `authoredOn`.

**Answers that arrive after the prescription.** eRegister sends the visit a few seconds after the prescription bundle, so the CDU may claim the Task before the answers exist. The CDU creates the prescription straight away and fills in the answers on its next checks. If they still haven't arrived when a data clerk opens the prescription, the CDU says so.

#### Latest viral load

The CDU shows the patient's latest viral load result and its collection date, whichever visit they came from. eRegister records them on the visit form:

| Answer | Observation code | Value | CDU field |
|---|---|---|---|
| HIVTC, Viral Load Result | eRegister `31cad86d-33be-4595-bb44-32b5bb9b1849` | `valueCodeableConcept`, one of: >=20 `167589df-be32-47c5-a0b4-bf7990011a9d`, <20 `bfe3610a-82d2-4031-997e-82011f4d997c`, Undetectable `3e95557e-1110-4d33-b328-0e15a172e7b8` | Latest VL result: `>= 20 copies/mL`, `< 20 copies/mL` or `Undetectable` |
| HIVTC, Viral Load Blood drawn date | eRegister `3954630b-6422-4558-a3ba-333111c4587a` | `valueDateTime`, on the same Encounter as the result | Latest VL collection date. Without it, the result's `effectiveDateTime` |

The CDU reads the patient's most recent result, then the blood drawn date on its Encounter:

```
GET [base]/Observation?subject=Patient/{id}&code={eregister-concept}|31cad86d-33be-4595-bb44-32b5bb9b1849,http://loinc.org|25836-8&_sort=-date&_count=1
GET [base]/Observation?encounter={result's Encounter}&code={eregister-concept}|3954630b-6422-4558-a3ba-333111c4587a
```

A result coded LOINC `25836-8` (HIV-1 RNA, viral load; also CIEL `856`), for example from a laboratory system, is read too: `valueQuantity` is shown in copies/mL, with its comparator.

#### Dates

The CDU works out how much medicine to supply from three dates, which must follow this order:

> `authoredOn` (prescription date) < requested pickup date < next clinical visit date

- **Requested pickup date:** the day the patient collects the CDU parcel. Leave the CDU time to produce and deliver it; the same day as the prescription is too soon.
- **Next clinical visit date:** the ART follow-up date (above), or the Next Clinical Visit Date extension. The CDU supplies medicine from the pickup date until this date.
- `dispenseRequest.expectedSupplyDuration` should cover the same period: from the requested pickup date to the next clinical visit.

#### Other resources

The repository may hold other data, such as lab orders and results. This contract covers only what the CDU reads; the CDU ignores everything else.

### INT-02: the CDU claims the work

The CDU polls for Tasks it owns that are still `requested`:

```
GET [base]/Task?status=requested&owner=Organization/1-LESOTHO-CDU
```

It claims each one by setting `status = accepted` and `businessStatus = received`. Example: [fulfilment Task claimed by the CDU](Task-ExampleClaimedTask.html).

The CDU polls on `status`, not `_lastUpdated`, because `_lastUpdated` can silently skip records that commit late.

### INT-03: the CDU publishes progress

As the prescription moves through the CDU, the CDU updates the same Task, following the tables above. The CDU publishes **only these state changes**. Internal steps, such as moving from picking to dispensing, don't change what the facility sees.

- `lastModified` is set on every update.
- When the CDU returns a prescription to the facility, `statusReason` carries the first reason as a code from [CDU Rejection Reasons](ValueSet-cdu-rejection-reason.html), with every reason in its text.
- When a parcel is collected or confirmed back at the CDU, the time goes in `executionPeriod.end`.
- Collected and returned-uncollected come only from statuses that Collect & Go has **confirmed**.

### INT-03 read back: eRegister updates itself

eRegister reads the Tasks back in two ways.

**One prescription**, for example to show on the patient's profile:

```
GET [base]/MedicationRequest?_id={id}&_revinclude=Task:focus
```

**Keeping up to date.** eRegister keeps the list of prescriptions it still considers open and asks for their Tasks by identifier, up to 50 per request. A comma means OR:

```
GET [base]/Task?identifier=http://fhir.health.gov.ls/sid/cdu-fulfilment-task|{order UUID 1},
    http://fhir.health.gov.ls/sid/cdu-fulfilment-task|{order UUID 2},…&_count=50
```

(Shown on two lines here for readability; the request is one URL.)

- **Don't filter on status**, for example `status:not=completed`. A Task that completes drops out of such a search, so eRegister would never learn that the parcel was collected.
- A prescription leaves the open list once its Task is **`completed`, `failed` or `cancelled`**.
- Keep polling `rejected` and `on-hold` Tasks: they are waiting for the facility or the patient.

What eRegister records when a prescription completes (for example dispensing history or the next pickup) is up to eRegister. This guide fixes only what it reads.

**Not yet in the contract: what was dispensed.** A Task says *that* the parcel was collected, not *what* was in it. Whether the CDU should also publish a MedicationDispense depends on whether eRegister needs the dispensed products. See open decision 9 on the [Home](index.html#open-decisions) page.

### Status values

`Task.businessStatus` is bound (required) to [CDU Fulfilment Status](ValueSet-cdu-fulfilment-status.html):

| Code | Shown to the facility as | Meaning |
|---|---|---|
| `received` | Received | The prescription reached the CDU and is being checked. |
| `returned-to-facility` | Returned to facility | Action is required by the prescriber. |
| `query-raised` | Query raised | The CDU is contacting the patient to resolve a detail. |
| `in-preparation` | In preparation | The parcel is in production. |
| `ready-for-dispatch` | Ready for dispatch | Packed and awaiting the delivery run. |
| `dispatched` | Dispatched | En route to the collection point. |
| `collected` | Collected | The patient collected the parcel. |
| `uncollected-returned` | Returned uncollected | The parcel came back to the CDU uncollected. |
| `cancelled` | Cancelled | The CDU will not fulfil this prescription. |

The [code system page](CodeSystem-cdu-fulfilment-status.html) is the authoritative list.
