# Project Audit — Zippto Night Owl Analytics

**Audit Date:** 2026-12-27  
**Scope:** Full-stack inspection of `src/`, `sql/`, `notebooks/`, `dashboard/`, `reports/`, `tests/`, `requirements.txt`, and GitHub readiness.

## 1. Architecture & Code Quality
- **Modularity:** Clean separation between `src/` (data loading, cleaning, feature engineering, metrics, unit economics, experiment analysis, forecasting, validation), `sql/` (schema, cleaning, 12 business questions, experiment readout), `dashboard/`, and `tests/`.
- **Circular Dependencies:** None detected.
- **SQL ↔ Python Consistency:** All 12 queries in `sql/business_questions.sql` cross-checked against Python (`data/exports/business_answers.csv`).

## 2. Issues Identified & Fixed
| Severity | Location | Issue | Resolution |
| :--- | :--- | :--- | :--- |
| Medium | `dashboard/pages/7_Customer_Insights.py` | Uses private pandas `hist._append(fut)` | Replaced with `pd.concat([hist, fut], ignore_index=True)` |
| Low | `src/experiment_analysis.py` | Unused `import numpy as np` | Removed unused import |
| Medium | `dashboard/pages/8_AI_Assistant.py` | `APPROVED_TABLES` defined but not checked in `validate_readonly_sql()` | Added table-allowlist check or explicit read-only validation |
| Medium | `dashboard/pages/` | Missing `9_Reports.py` for executive PDFs & CSV exports | Added `9_Reports.py` with download buttons & previews |
| UI/UX | `dashboard/app.py` & pages | Missing top status header (period, dataset status, refresh time), Contribution Margin KPI card on home, and consistent Plotly hover/currency formatting | Upgraded dark-navy/charcoal SaaS theme, branded sidebar, top status bar, 8 KPI cards, and Plotly formatting |

## 3. Data & Metric Validation
- Raw rows: `340,249` → Clean delivered orders: `316,981` (`ValidationResult.passed = True`).
- Zero-order store-nights (`224` store-nights per city post-launch at `₹2,300/night`) accurately included in Night Contribution Margin.
- Experiment denominators include all `42,000` assigned users (`21,098` `free_delivery`, `20,902` `control`), including zero-order users.
