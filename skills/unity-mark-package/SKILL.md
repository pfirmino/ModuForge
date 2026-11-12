
---
name: unity-mark-package
description: Mark a folder as a external package in THIRD_PARTY_PACKAGE.md
---

# Unity Mark Package

## Trigger

Use this skill when:
- Need to mark Unity development package as a third party package.

## Procedure

1. Check if `THIRD_PARTY_PACKAGE.md` exists in `.artifacts/`. If it doesn't create the file.
2. Check if the package-name or path already exists in the list. 
3. If it exists, ask the user if it should be updated.
4. If it doesn't, include it in the list.

## Third Party package entry structure

- package-name: `string`, path: `path/to/package_folder`, description: `string`

## Guardrails

- The folder or a package with the same name is already listed in `THIRD_PARTY_PACKAGE.md`. Ask the user what to do.

## Completion

The skill succeeds when:
- `.artifacts/THIRD_PARTY_PACKAGE.md` exists.
- The requested package was successfully included in the md file.
