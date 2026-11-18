# 11footy maintainer qualification request — draft

**Status:** Draft only. No message has been sent.  
**Target:** 11footy dataset maintainer  
**Project:** OpenFooty-Data-Engine, non-commercial research and personal-use qualification

Hello,

Thank you for publishing the 11footy dataset and its CC BY-NC 4.0 terms. We have retrieved and structurally audited the `11footy-2026-11-10` Premier League CSV release. The archive checksum matches the publisher's `SHA256SUMS` entry, and the detached Ed25519 signature is mathematically valid. We have not independently authenticated the signing-key identity, so the dataset remains quarantined.

Could you please clarify the following so we can determine whether the dataset is suitable for a non-commercial research workflow?

## 1. Signing-key identity
- Is the Ed25519 key fingerprint `SHA256:EVCaZvE/5gajykcbJc24NjdMRNi7N260ZDODL5549mA` your current release-signing key?
- Could you publish the public key and fingerprint through a second, independently verifiable channel (for example, your official website or a signed release/tag)?
- What is the process for key rotation or revocation?

## 2. Table/layer source lineage
For each table or layer — match results, report/feed team statistics, summary/play-by-play/correction events, tracked/commentary shots, lineups, player statistics, standings, absences, venues and referees — could you identify:
- The original upstream publisher or source category;
- Whether it is official, licensed, publicly accessible, manually collected, or independently derived;
- The collection method and update/correction process; and
- Any source-specific restrictions, exclusions or attribution requirements?

We understand the VDF schema does not include provider names. A companion lineage schedule at table/layer level would be sufficient for an initial review; record-level source references would be even better where available.

## 3. Rights and intended use
- Do you have authority from the relevant upstream rights holders to distribute each included layer under CC BY-NC 4.0?
- Does the licence permit non-commercial statistical research, model development/training, back-testing and evaluation?
- May a non-commercial research project publish aggregate findings and derived probability predictions, without redistributing raw records?
- Are there any upstream layers that must be excluded from model development or retained only for private inspection?
- Are player absence, birth-date and other personal-data fields subject to separate conditions?

## 4. Release cadence
- Is the public dataset rebuilt after each round for all competitions and all tables?
- Is there a planned date/tag for the next public release?
- Are corrections and historical changes documented between releases?

We will preserve attribution, identify modifications, keep the dataset non-commercial, exclude personal/absence fields pending review, and avoid redistribution or production use unless the applicable rights are clear.

Thank you for your time.

OpenFooty-Data-Engine
