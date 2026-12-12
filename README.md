# Instagram Followers List

<div align="center">

[![Project Status: Unsupported](https://img.shields.io/badge/status-deprecated%20(master)-red.svg)](https://github.com/marcelnishihara/instagram-followers-list/issues/1)
[![New Branch: v1.0.0](https://img.shields.io/badge/feat%2Fsqlite--analyzer-v1.0.0-success.svg)](https://github.com/marcelnishihara/instagram-followers-list/tree/feat/sqlite-analyzer)
[![Python Version](https://img.shields.io/badge/python-3.7%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Selenium](https://img.shields.io/badge/Selenium-ChromeDriver-43B02A.svg?logo=selenium&logoColor=white)](https://www.selenium.dev/)

*A Python script that extracts Instagram followers and following lists from a given username using Selenium.*

[Overview](#overview) •
[Warning: Project Out-of-Date](#warning-project-out-of-date) •
[2FA Requirement](#warning-2fa-two-factor-authentication) •
[ChromeDriver](#chromedriver) •
[Directory Structure](#directory-structure) •
[Preparing the Environment](#preparing-the-environment) •
[Running the Script](#running-the-script)

</div>

---

## Overview

`instagram-followers-list` (on `master`) is a legacy Python automation script built with Selenium and ChromeDriver to log into Instagram and scrape the followers and following lists of a target account.

## Warning: Project Out-of-Date

> [!WARNING]
> This legacy Selenium code on `master` hasn't been working since Meta updated the Instagram interface for desktop systems (last quarter of 2022). See [Issue #1 (XPath Out of Date)](https://github.com/marcelnishihara/instagram-followers-list/issues/1#issue-1573126008) and [Issue #2 (Method `scrollTo()` isn't working)](https://github.com/marcelnishihara/instagram-followers-list/issues/2) before forking this branch.

> [!TIP]
> **New Architecture (`v1.0.0`):** Active development has moved to the [`feat/sqlite-analyzer`](https://github.com/marcelnishihara/instagram-followers-list/tree/feat/sqlite-analyzer) branch, which replaces fragile browser scraping with a Specification-Driven Development (SDD) Python analyzer backed by official Instagram `.zip` exports and local SQLite.

## Warning: 2FA (Two-factor Authentication)

For security reasons, ensure that your Instagram account is already set up with 2FA (two-factor authentication); otherwise, this script won't be useful.

## ChromeDriver

Make sure to download the correct WebDriver for your Operating System and Google Chrome version. Select the matching release from the [official Google repository](https://chromedriver.chromium.org/downloads), download the ZIP file, extract it, and save the `chromedriver` binary into the `tools/` folder. Afterward, run the commands listed in [Preparing the Environment](#preparing-the-environment).

## Directory Structure

```text
instagram-followers-list/
├── instagram/                # Core Instagram Selenium scraper helpers
├── sources/                  # Externalized XPath selectors (paths.json)
├── tools/                    # ChromeDriver binary directory
├── main.py                   # Entrypoint script
├── requirements.txt          # Python dependencies
└── .gitignore
```

## Preparing the Environment

### GNU/Linux (Terminal)

```bash
virtualenv env -p python3
source env/bin/activate
pip install -r requirements.txt
```

### MS Windows (PowerShell)

```powershell
py -m venv env
.\env\Scripts\activate
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
```

## Running the Script

### GNU/Linux (Terminal)

```bash
python3.7 main.py
```

### MS Windows (PowerShell)

```powershell
py .\main.py
```
