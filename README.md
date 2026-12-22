# Meridian Rating Copilot

An insurance rating dislocation demo with two independent synthetic portfolios. Compare prices, explain changes, test alternative factors, ask questions by text or voice, and export the evidence. All data are fictional. A person must review every pricing decision.

## Open the app

Extract the entire project. From this folder, start the optional local server with Python 3.

    python serve.py

Open http://127.0.0.1:8765/ and choose **P&C portfolio** or **Auto policies**. On Windows, the command may be **py serve.py**. Stop the server with Ctrl+C. The server only serves the bundled pages, the synthetic auto CSV and the two PDF briefs. Running it requires no external Python packages or keys. For offline viewing, open Copilot.html or auto.html in a modern browser.

## Try a demonstration

- Ask “How many policies are critical because of changes in the rating model?” The original P&C portfolio has 17 observed critical changes, of which 14 are critical from the model alone. Ask “Which policies are critical based on dollars alone?” to find SYN-004.
- Open **Auto policies** and then **Vehicles**. Ask “How many SUVs have a safe driver discount?” and “What is their total new premium?” Explain AUTO-025 through AUTO-030 to isolate changes in mileage, discount, limit, deductible, exposure and coverage.
- In **Impact charts**, select a histogram bar or severity cell. Choose a policy in the waterfall to reconcile its full dollar movement.
- Ask “Set SUV factor to 1.15” on the auto page. Seven premiums fall, 23 remain unchanged and the total becomes $51,219.43. **Scenario lab** can combine factors and impose a cap against old premiums. New terms stay fixed. New chat clears conversation context. Reset to new clears a custom simulation.
- **Reports & evidence** exports the active data as CSV or a printable report. The PDF briefs cover the original samples.
- **Import CSV** provides the template for the active portfolio. Use fictional inputs only. Match headers, categories and units exactly. Supply unique IDs from SYN-001 to SYN-999 or AUTO-001 to AUTO-999. Use plain numbers without currency symbols or thousands separators. If a reference premium is supplied, it must match the recalculated amount. Leave reference cells empty to calculate them. Files stay in that browser tab. Switching pages or reloading resets the session.
- For a short judge demo, import `judge-demo-4-policies.csv`. It loads four fictional policies, recalculates both old and new premiums, and leaves the AI explanation feature available. Ask “How many premiums increased?” and enable AI explanations for a plain-English interpretation.

## Upload to GitHub

Create an empty GitHub repository. Choose private visibility if the code must stay private. Do not initialize the new repository with a README, license or .gitignore. Extract the ZIP and run these commands inside the directory containing this README. Replace YOUR-USERNAME and YOUR-REPOSITORY with your actual names.

    git init -b main
    git add .
    git status
    git commit -m "Add Meridian insurance rating copilot"
    git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
    git push -u origin main

For a repository that already contains files, clone it first, copy this project's contents into the clone, review the changes, and commit and push normally. No force push is required.

### Optional GitHub Pages deployment

The docs directory already contains the static app, both PDF briefs, and synthetic auto CSV. In the repository select **Settings > Pages > Build and deployment > Deploy from a branch**, select **main** and **/docs**, then save. Check your plan and audience before enabling Pages. Files published to Pages may be accessible to anyone. Keep private data and secrets out of docs. The local Ollama integration is excluded from this static build.

## Rebuild and test

Use Python 3.11 or 3.12 and Node.js 20 or newer. Create and activate a Python virtual environment first if desired.

    python -m pip install -r requirements.txt
    python build.py
    python build_site.py
    python checks.py
    node test_queries.cjs docs/index.html
    node test_auto.cjs docs/auto.html
    python verify_scenarios.py docs/index.html
    python verify_auto.py docs/auto.html

The build reads synthetic.xlsx and regenerates both dashboards and their reports. The private run ID changes on each rebuild. The static build keeps only the necessary data fields. The included GitHub Actions workflow checks the build and calculations on each push or pull request.

Optional browser tests use Playwright and Chromium. They simulate voice, exercise the AI fallback, and test scenario controls, CSV import and exports. They do not record actual audio.

    python -m pip install -r requirements-dev.txt
    python -m playwright install chromium
    python test_voice.py
    python test_lab.py

The PDF files and offline language model are already built. To regenerate the model, run **python train_caption.py** before **python build.py**. To regenerate the sample PDF briefs, install the development dependencies and Noto Sans Regular and Bold at the paths in report_layout.py, then run **python brief.py**, **python auto_brief.py** and **python build_site.py**. The briefs contain checked figures specific to the bundled samples. Update them if assumptions change.

## How the model works

The premium equals base rate times exposure, all category multipliers and the plan level. Prices round to cents at each priced state, with ties to even. Change exposure first, apply the new rates to old choices at the new exposure, then update policy selections. The ordered differences sum to the observed change. Interactions are allocated to later steps. Do not add a subtotal to its own components.

The observed denominator is the old premium. The rating-only denominator is the old price at new exposure. A and B are hypothetical plans compared with new premiums. Severity uses either the absolute percentage or absolute dollar trigger and takes the highest qualifying band.

| Portfolio | Critical | High | Medium |
|---|---|---|---|
| P&C | 30% or $25,000 | 20% or $15,000 | 10% or $5,000 |
| Auto | 30% or $500 | 20% or $300 | 10% or $150 |

The auto thresholds reflect smaller demonstration premiums. Vehicle class, mileage band, combined liability limit and one discount factor are additional multipliers. Exposure is in vehicle-years. Light denotes fewer than 7,500 annual miles, Typical spans 7,500–14,999, Heavy begins at 15,000. Make, model and model year describe a car and have no independent price effect.

## Language, estimates and limitations

The calculator interprets supported English prompts and computes amounts directly. Verify filters shown in replies. Unsupported or ambiguous wording can give a wrong selection. Each sample has a separate 48-tree random forest trained with leave-one-out predictions on old attributes. The mean absolute errors are about 1.55 percentage points for P&C and 7.26 for auto. Estimates are disabled for imported data. These small synthetic examples cannot establish real-world accuracy.

**AI explanations** and **Generate AI summary** can run a small domain-specific neural next-word model embedded in the page. Its decoder is limited to reviewed sentence patterns. The calculator fills amounts after generation. The optional browser Prompt API can produce freer text or rephrase an unmatched question. A compatible browser may offer a model download. Review all AI interpretations. On localhost only, an optional Ollama service can supply a second interpretation with llama3.2:3b or an OLLAMA_MODEL override.

**Talk** needs browser support, permission and a secure context such as HTTPS or localhost. Use **Speak replies** or **Play reply** to hear calculated results. Browser or OS speech services may process speech online. No real policies, quotes, approvals or filings are supported.

## Project map

| Files | Purpose |
|---|---|
| reprice.py, demo.py, synthetic.xlsx, data/ | P&C engine, optional workbook generator, sample, CSV reports and trace metadata |
| auto.py, auto-factors.json, synthetic-auto.csv, auto-results.csv | Auto data, assumptions, pricing and outputs |
| build.py, render.py, build_site.py | Build standalone dashboards and GitHub Pages files |
| template.html, lab.html, lab.js | Layout, interaction, speech, scenarios, charts, reports and import |
| queries.js, vehicle.js, engine.js | Conversation, vehicle filters, calculations and validation |
| train_caption.py, caption-model.json, local_ai.js | Trainable constrained narrative model, weights and browser inference |
| serve.py, Copilot.html, auto.html | Local server and portable apps |
| brief.py, auto_brief.py, report_layout.py, PDF files | Source and output for both sample evidence briefs |
| checks.py, verify_*.py, test_* | Calculation, chatbot and interface tests |
| docs/ | Ready-to-publish static site |
