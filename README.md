# qp_confluence_to_md

This repository provides a modular Python tool to export the **DS Quality Framework** (and its selected guidance and template pages) from the **DAT** Confluence space into clean, publication-ready Markdown files.

It preserves tables, converts in-scope Confluence links into local relative Markdown links (`[Page Title](./Page%20Title.md)`), standardises template filenames (`*_template.md`), and generates an MkDocs navigation snippet (`generated_nav.yml`) for documentation sites such as GitHub Pages.

---

## Project Structure

- `config.py` — Central configuration for Confluence credentials, output folders, page IDs, kept guidance titles, and template naming rules.
- `confluence_client.py` — Handles Confluence REST API requests (`get_page_by_id`, `get_child_pages`).
- `markdown_converter.py` — Converts Confluence XHTML macros and HTML into clean Markdown.
- `exporter.py` — Handles filename formatting (`*_template.md`), file saving, relative link rewriting, and `generated_nav.yml` creation.
- `run_export.py` — Main driver script that runs the bounded export.
- `postprocess_markdowns.py` — Post-processing script that redacts internal/excluded links and cleans up wording across exported `.md` files.

---

## Features

- **Bounded Scope Discovery:** Exports the root **DS Quality Framework** pages, selected **Guidance** pages (_Introduction to Quality Assurance_, _Role Descriptions Guide_, _Assumptions Log Guide_, _Risk Log Guide_), and **Templates**.
- **Template Naming Convention:** Strips the `DS_xxx- ` prefix from template pages and appends `_template` (e.g. `Scope_template.md`).
- **Table & Macro Conversion:** Converts Confluence tables, expand blocks, callouts, and status badges into readable Markdown.
- **Local Linking & Redaction:** Rewrites in-scope Confluence URLs to relative `.md` links and automatically redacts out-of-scope or internal-only links via `postprocess_markdowns.py`.
- **MkDocs Navigation Generation:** Outputs `generated_nav.yml` matching the exported folder structure.
- **Secure Authentication:** Uses a local `.env` file to keep your API token out of version control.

---

## Prerequisites

- **Python 3.10+** installed on your machine.
- A **Confluence Personal Access Token (PAT)** from your NHS Confluence account.

---

## Setup & Usage

### 1. Clone the Repository

Open your terminal, clone the repository, and navigate into the project folder:

```bash
git clone [https://github.com/lilianavalles/qp_confluence_to_md.git](https://github.com/lilianavalles/qp_confluence_to_md.git)
cd qp_confluence_to_md
```

### 2. Install Dependencies

Install the required Python packages using `pip`:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the example environment file and add your Confluence Personal Access Token:

```bash
cp .env.example .env
```

Open `.env` in your editor and set `CONFLUENCE_API_TOKEN` (and `CONFLUENCE_BASE_URL` / `CONFLUENCE_SPACE_KEY` if needed).

### 4. Review Export Settings (Optional)

Open `config.py` if you need to update page IDs (`SEED_PAGE_ID`, `GUIDANCE_PARENT_ID`, `TEMPLATES_PARENT_ID`), modify `KEPT_GUIDANCE_TITLES`, or adjust template naming rules.

### 5. Run the Exporter

```bash
python run_export.py
```

This exports the Markdown files into `./qaf/` (with `guidance/` and `templates/` subfolders) and writes `generated_nav.yml`.

### 6. Run Markdown Post-Processing

```bash
python postprocess_markdowns.py
```

This redacts internal/excluded links and applies custom text rewrites defined in `postprocess_markdowns.py`.

### 7. Final Manual Review

Review the generated files in `./qaf/` to check for any remaining phrasing adjustments, formatting quirks, or references specific to internal teams or reports.
#### Manual Corrections
•	Ensure the mkdocs.yml file on the website repo
•	Manually fix those pages with weird formatting: Role Descriptions Guide needs <br><br>, <ul><li> and </li><li> HTML lists inside Markdown table cells render with proper bullet indentation and spacing
•	The Assumptions Log Guide, Risk log template are all wrong, it needs htmls fixing as well. An LLM can do it for you, or simply keep the original file and amend directly on the website repo.
•	The project closure template can do with removing ### from first paragraph, the same as lessons learnt. Also, the project closure template on the last section needs to manually amend to add the boxes of checklist
•	The DS Quality Framework templates isn’t created by the script and needs to be amended manually directly on the repo.
Add more to the list as you find them.

