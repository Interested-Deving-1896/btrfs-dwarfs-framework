# Optional SOGI educational-resource catalogue

Status: **proposed consumer contract only**. This document does not claim that BDFS currently ships, fetches, installs or enforces SOGI resources.

FSA owns the Agnostic Sogi123 Engine and its lifecycle ([FSA #1535](https://github.com/Interested-Deving-1896/fork-sync-all/issues/1535)). UAAPI defines the versioned metadata contract ([UAAPI #54](https://github.com/Interested-Deving-1896/unified-agnostic-api/issues/54), draft schema PR [#55](https://github.com/Interested-Deving-1896/unified-agnostic-api/pull/55)). BDFS is an optional downstream consumer.

## Intended BDFS behavior

- Accept a validated, versioned metadata-only catalogue as an optional documentation/resource bundle.
- Preserve canonical URLs, publisher attribution, region, resource type, language, explicit suitability notes, license state, source status, provenance and freshness.
- Make the catalogue available offline as metadata and links. Do not bundle lesson plans, PDFs, images or other third-party content unless its license and permissions are verified.
- Present metadata through accessible documentation and CLI output, including keyboard navigation, screen-reader semantics, high-contrast rendering, Braille and text-to-speech paths where those outputs are supported.
- Remain useful without network access. Never require a background service, telemetry, account or external request.
- Keep the feature opt-in and user-controlled. Do not add system defaults, package policy, filtering, account restrictions or OS-level enforcement.

## Source and provenance boundaries

Initial references include [SOGI 123](https://www.sogieducation.org/), its [British Columbia resources](https://www.sogieducation.org/our-work/where-we-support/british-columbia/), and the independent [Robert Quartermain Centre for SOGI-Inclusive Excellence in Education at UBC](https://sogi.educ.ubc.ca/).

SOGI 123's own site reports ARC Foundation is winding down and a possible transition is being explored; its update does not announce a successor agreement. The BC government's November 25, 2026 announcement about removing SOGI 123 materials from provincial government resources is a separate policy statement. BDFS must preserve these source distinctions and timestamps rather than infer a current government program, affiliation or endorsement.

All license states remain unknown until reviewed. Metadata linking is the default. Unknown license, source status or freshness is never treated as permission to copy content.

## Privacy and safety

This consumer must never collect, infer, label, score or profile anyone's sexual orientation, gender identity or gender expression. It must not ingest student records, classroom rosters, private communications, family data or identifiable personal stories. No user-level analytics or identity-based recommendations are permitted. No personal disclosure is required to browse the resource metadata.

This is not a curriculum authority, legal service, clinical service, counseling tool, safeguarding system or mechanism for evaluating educators, students or families. BDFS must not enforce beliefs, identity labels or education policy at OS/image level.

## Acceptance before implementation

1. Consume the exact FSA/UAAPI versioned schema without forking or silently extending it.
2. Validate offline fixtures and reject unknown schema versions, malformed URLs, duplicate IDs and invalid provenance.
3. Preserve unknown license/freshness/source states.
4. Demonstrate accessible offline metadata presentation with no network dependency.
5. Test that the consumer performs no host mutation, telemetry, identity inference or content republication.
6. Keep packaging, image integration and any network fetch path opt-in and separately reviewed.

No live RootFS/Btrfs mutation, package installation, image publication, release, mirror propagation or default-branch write is part of this proposal.
