# ![App Forge by Scyens — Android, iOS and backend](docs/app-forge.svg)

[![Tests](https://github.com/Scyens/app-forge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Scyens/app-forge/actions/workflows/ci.yml)  **[Download the skill](https://github.com/Scyens/app-forge/releases/latest/download/app-forge.skill)**  ·  [Releases](https://github.com/Scyens/app-forge/releases)  ·  [Français](README.md)

**App Forge** gives a coding agent a workflow for building or extending a mobile app and its backend. Each feature has a user journey, a way to test it, and a record of what worked on each target platform. The skill, templates and command-line messages are in French.

## Quick start

Import [`app-forge.skill`](https://github.com/Scyens/app-forge/releases/latest/download/app-forge.skill) in a compatible agent, open a project and adapt the following prompt.

> Use App Forge to build a delivery app for Android and iOS with an API. Drivers should be able to confirm deliveries offline. Define acceptance criteria, simulate two network outages and check that each delivery reaches the server exactly once. Report results for each platform. Ask before deploying.

Start by reviewing the [project brief](assets/modeles/CAHIER.md). To continue in a new session, ask the agent to read the **Reprise** section of the [project log](assets/modeles/JOURNAL.md).

## Manual installation

Use Python 3.9+ and Git. In an empty directory containing the download, run the following commands. In Windows PowerShell, set `$env:PYTHONUTF8 = "1"` and use `py -3` in place of `python3`.

```sh
python3 -m zipfile -e app-forge.skill .
python3 app-forge/scripts/autotest.py
```

Place the resulting `app-forge/` folder in your agent’s skills directory. Keep the instructions, guides, scripts and assets together. Each [release](https://github.com/Scyens/app-forge/releases) includes `SHA256SUMS` for download verification.

## Try a local project

Run these commands from the directory containing `app-forge/`.

```sh
mkdir deliveries
python3 app-forge/scripts/chantier.py init --projet deliveries --nom "Deliveries" --taille S
python3 app-forge/scripts/chantier.py reprise --projet deliveries
```

The first command after `mkdir` creates nine documents under `deliveries/docs/chantier/` and preserves any existing files. After editing the brief, run `python3 app-forge/scripts/chantier.py verifie --projet deliveries` to see the remaining work.

The self-test marks unavailable checks as `absent`. You still need to test the actual app and backend. Android device control requires ADB. Building for iOS requires a Mac with Xcode 16 or later. Screenshot sheets require Pillow or FFmpeg with FFprobe. Keep credentials and signing keys outside the repository.

## Explore the project

| Resource | Contents |
| --- | --- |
| [Skill instructions](SKILL.md) | Workflow, approval points and completion criteria |
| [14 guides](references/) | App architecture, API design, offline behavior, testing and release preparation |
| [13 Python scripts](scripts/) | Project setup, network simulation, device control and package checks |
| [Templates](assets/modeles/) and [Xcode project](assets/projet-ios/) | Project records, SwiftUI starter and UI test scaffolding |

[Release history](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Report an issue](https://github.com/Scyens/app-forge/issues/new/choose) · [Security](SECURITY.md)
