# Design Document — eSim Tool Manager

## 1. Overview

The eSim Tool Manager is a command-line Python application created for the FOSSEE eSim Semester Long Internship 2026, Task 5.

The purpose of the project is to make it easier to manage external tools used with eSim. The current implementation supports Ngspice and KiCad and can detect whether they are installed, check their versions, check installation prerequisites, install missing tools, and verify the installation afterwards.

The project is intentionally kept small and procedural. Each major responsibility is placed in a separate module so that the code is easier to understand, test, and maintain.

## 2. FOSSEE Task 5 Scope

FOSSEE Task 5 provides six possible requirement areas, of which any two need to be addressed.

This implementation focuses on:

1. **Tool Installation Management**
2. **Dependency Checker**

Version checking is also included because the prototype deliverable explicitly requires the project to demonstrate both tool installation and version checking.

The application uses a command-line interface rather than a graphical interface.

## 3. Architecture

The project is divided into small modules, with each module having a specific responsibility.

```text
                         main.py
                           |
                           v
                    tools.py
                 Tool Registry
                           |
                           v
                    detector.py
               Tool Detection
                + Version Reading
                           |
                           v
               version_checker.py
                Version Comparison
                           |
                           v
             dependency_checker.py
               Dependency Checking
                           |
                           v
                  installer.py
                    Installation
                           |
                           v
                  Verification
                           |
              +------------+-------------+
              |                          |
              v                          v
        detector.py            version_checker.py
       Check executable        Check installed version


## 5. Out of scope / not implemented

Update command, log file, persistent config writes, `version_regex`, non-apt package managers. Items in the audit that concern these were found not applicable to this codebase and no such features were added; see TESTING.md.

