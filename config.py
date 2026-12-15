import os
from dotenv import load_dotenv

load_dotenv()

# Confluence connection settings
BASE_URL = os.getenv(
    "CONFLUENCE_BASE_URL", "https://nhsd-confluence.digital.nhs.uk"
).rstrip("/")
TOKEN = os.getenv("CONFLUENCE_API_TOKEN")
if not TOKEN:
    raise SystemExit(
        "ERROR: CONFLUENCE_API_TOKEN not set. Create a .env file or export it."
    )
SPACE_KEY = os.getenv("CONFLUENCE_SPACE_KEY", "DAT")

CONFLUENCE_HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

# Output directory and subfolder layout
OUTPUT_DIR = "./qaf"
TEMPLATES_SUBDIR = "templates"
GUIDANCE_SUBDIR = "guidance"
NAV_OUTPUT_PATH = "generated_nav.yml"
NAV_SEED_TITLE = "DS Quality Framework"
NAV_FOLDER_PREFIX = "qaf"

# Page IDs controlling export scope
SEED_PAGE_ID = "465639889"          # DS Quality Framework (Root level)
TEMPLATES_PARENT_ID = "1532337490"  # Templates parent page ID
GUIDANCE_PARENT_ID = "1429693086"   # Quality Framework Guides page ID

# Only export these guidance child pages (case-insensitive matching is used)
KEPT_GUIDANCE_TITLES = {
    "Introduction to Quality Assurance",
    "Role Descriptions Guide",
    "Assumptions Log Guide",
    "Risk Log Guide",
}

# Set to True if you also want the parent "Quality Framework Guides" page exported
INCLUDE_GUIDANCE_PARENT_PAGE = True

# Template filename rules: strip "DS_xxx- " prefix and append "_template"
TEMPLATE_PREFIX_PATTERN = r"^DS_xxx-\s*"
TEMPLATE_SUFFIX = "_template"