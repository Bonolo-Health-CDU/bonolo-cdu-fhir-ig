# Changelog

Each release of the `ls.moh.bonolo.cdu` package. Breaking changes carry a migration note (see README, working agreement).

## Guide update (December 2026, no package change)

- **Latest viral load:** documents how eRegister sends it, seen in its test pushes of 2 December: the "HIVTC, Viral Load Result" form answer, one of >=20, <20 or Undetectable, and the "Blood drawn date" answer on the same visit. Both use eRegister concept codes, not LOINC. Open decision 6 is no longer pending.

## 0.4.0 (November 2026)

Reworked after eRegister's second test push on 30 November, which was built against 0.3.0. The contract now follows what eRegister sends: the prescription bundle stays as in 0.3.0, and the CDU reads the extra data from the visit form answers eRegister already sends. The first 0.4.0 draft (Practitioner and AllergyIntolerance profiles, a visit-type extension, mandatory next clinical visit date) was never installed on the repository and is withdrawn.

**Added**
- **Exchange workflow page:** the visit form answers the CDU reads (visit type, ART follow-up date, allergies, pickup district), with their codes; how the CDU matches them to a prescription; and that they may arrive after it.
- **Latest viral load:** the CDU reads the patient's latest viral load Observation (LOINC `25836-8`).
- **`MedicationRequest.encounter`** (optional, MustSupport): the consultation Encounter. When set, the CDU finds the visit form answers by it.
- **Dates:** the order the three dates must follow.
- **The CDU's Organization** is `Organization/1-LESOTHO-CDU` in all examples.
- **Code system titles:** `CDU Rejection Reason Codes` and `CDU Fulfilment Status Codes`, so they differ from their value sets' titles, which the new page template requires.
- **Open decisions** updated: identifier systems, regimen codes, viral load, allergies and the CDU's Organization are agreed.

**Breaking: every reference to a resource must carry `reference`.** Applies to the patient, facility, pickup point and Task links. A reference with only a `display` was valid FHIR but useless to the CDU. The prescriber stays text (`requester.display`).
- *Migration:* none for eRegister, which already sends references.

**Bundle entries carry no `id`.** The example bundle no longer sets one; the server assigns IDs.

## 0.3.0 (November 2026)

**Regimens.** `art-regimen` now holds 24 codes from the national regimen list, up from two: `1j 1k 1m 1n 1p 1q 2c 2d 2g 2i 2j 2k 2l 2m 2n 2o 2p 2s 4g 4h 4j 4l 5f 5g`. Displays use the national short form with slashes, for example `TDF/3TC/DTG` (was `TDF-3TC-DTG`).

Left out until confirmed with the MoH Pharmacy Directorate and the eRegister team:
- `5h`, which the list gives as both ABC/3TC/LPV/r and ABC/3TC/ATV/r.
- TDF/3TC/ATV/r, which the list gives without a code.

**Breaking: `1f` (TDF/3TC/EFV) removed.** It is not on the national list.
- *Migration:* a prescription coded `1f` is now rejected by the repository. eRegister must not send it until it is re-added. No data needs converting, because no live prescriptions exist yet.
- *Display change:* a message that sends `1j` with the old display `TDF-3TC-DTG` still validates on its code. The validator may warn about the display text.

## 0.2.0 (October 2026)

First packaged contract (`scripts/package.sh`). `Task.businessStatus` became optional (`0..1`), so a Task can be created as *requested* before the CDU sets a status. Examples for the *requested* and *claimed* Task.

## 0.1.0 (October 2026)

Initial guide with the definitions agreed in NAMING.md.
