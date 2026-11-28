# ITOMS Full-Stack Engineer Skill

**Name:** itoms-fullstack-engineer  
**Version:** 1.0.0  
**Package status:** Consolidated for all 29 selected Full-Stack decisions  
**Runtime assumptions:** Python/Flask, native MySQL, Flask/Jinja2, Bootstrap and modular JavaScript.

## Package contents

- SKILL.md — agent instructions, authority, workflow, validation and deliverables.
- references/decision-baseline.md — all 29 selected options, meanings and provenance.
- references/engineering-playbook.md — end-to-end engineering standards.
- references/reusable-patterns.md — documented templates, shared patterns, conventions and reference snippets (D26 Option 3).
- references/validation-checklist.md — representative-module acceptance checklist.

## Installation

Copy the itoms-fullstack-engineer directory into the target agent's supported skills directory. Preserve the directory name and relative references/ paths. Follow the target agent's skill discovery/reload instructions.

## Validation scope

This package is checked for:
- valid YAML frontmatter and matching skill name/version;
- all referenced files existing in the package;
- all 29 decision IDs and selected options represented in the decision baseline;
- D4 correctly recorded as MySQL DBMS (not Direct SQL);
- D26 correctly recorded as Option 3;
- no stale claim that D4, D5–D14, D17–D20 or D26 are unverified;
- consistency with the approved Flask/native-MySQL/Bootstrap stack and no-ORM constraint;
- alignment of playbook, reusable patterns and validation checklist.

This is a documentation/package consistency validation, not proof of installation in OpenCode, Qoder or Hermes, nor a claim of production readiness.
