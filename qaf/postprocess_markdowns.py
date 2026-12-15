import os
import re
from urllib.parse import unquote

# ==============================================================================
# CONFIGURATION — MODIFY THESE SECTIONS TO CUSTOMISE REDACTION & LINK RULES
# ==============================================================================

# 1. Root folder containing your exported Markdown files
TARGET_DIR = "./qaf"

# 2. Only these guidance files are kept in qaf/guidance/.
#    Any relative link pointing to a guidance file NOT in this set will be redacted.
KEPT_GUIDANCE_FILES = {
    "Introduction to Quality Assurance.md",
    "Role Descriptions Guide.md",
    "Assumptions Log Guide.md",
    "Risk Log Guide.md",
}

# 3. External domains that are ALWAYS allowed (public/external documentation).
#    Any http(s) link whose domain is NOT in this list (e.g., nhs.sharepoint.com,
#    nhsd-confluence.digital.nhs.uk) will be treated as internal and redacted.
#    EDIT THIS LIST if you want to allow or block specific external domains.
ALLOWED_EXTERNAL_DOMAINS = (
    "gov.uk",
    "nhsdigital.github.io",
    "best-practice-and-impact.github.io",
    "agilemanifesto.org",
    "transform.england.nhs.uk",
)

# 4. Exact line/sentence rewrites for references to excluded guidance or internal docs.
#    CHANGE THE REPLACEMENT VALUES BELOW to adjust how sentences read after redaction.
#    Set replacement to "" to delete the entire matching line/bullet.
TEXT_REWRITES = [
    # --- 📦 Project Closure.md: link to excluded SLA guidance.md ---
    (
        r"Document and agree an SLA with any collaborating teams, as required\.\s*"
        r"Guidance on how to do this can be found \[here\]\(\./guidance/SLA%20guidance\.md\) in the QP Hub\.",
        "Document and agree an SLA with any collaborating teams, as required.",
    ),
    # --- 🔎 Transparency.md: link to excluded Model Quality Assurance guidance ---
    (
        r"See\s*\[Model Quality Assurance and Business Critical Models\]"
        r"\(\./guidance/Model%20Quality%20Assurance%20and%20Business%20Critical%20Models\.md\) for guidance",
        "Follow organisational guidance for business-critical models.",
    ),
    # --- 🔎 Transparency.md: Model Card internal link -> point to exported template (or change to plain text) ---
    (
        r"Model Card _\(internal Confluence link\)_",
        "[Model Card template](./templates/Model%20Card%20-Model%20Name-_template.md)",
    ),
    # --- 🗺️ Roadmap.md: broken TRLs Guide artifact ---
    (
        r"Technology Readiness Levels \(TRLs\) Guide _\(internal Confluence link\)_\+Guide\)",
        "",
    ),
    # --- 📊 Data.md: internal Data Science Data Catalogue ---
    (
        r"Consult and contribute to the Data Science Data Catalogue _\(internal Confluence link\)_",
        "Consult and contribute to available data catalogues",
    ),
    # --- 📣 Communication & Marketing.md: internal Confluence links ---
    (
        r"\*\*Key Exploitable Results\*\*\s*\(KERs\)\s*_\(internal Confluence link\)_",
        "**Key Exploitable Results** (KERs)",
    ),
    (
        r"\*\*Target Groups\s*_\(internal Confluence link\)_\*\*",
        "**Target Groups**",
    ),
    (
        r"\(using the\s*Marketing routes\s*_\(internal Confluence link\)_\)",
        "",
    ),
    (
        r"^\|\s*SHOULD\s*\|\s*\*\s*Check the\s*Marketing & Engagement toolkit\s*_\(internal Confluence link\)_.*\|\s*$",
        "",
    ),
    (
        r"\(find out which one here\s*Marketing routes\s*_\(internal Confluence link\)_\)",
        "",
    ),
    (
        r"See C&M: Approvals for Engagements and Publishing\s*_\(internal Confluence link\)_",
        "Ensure approvals are obtained before external publishing.",
    ),
]

# 5. If True, any bullet item (* ... or - ...) whose link was redacted as internal/excluded
#    is removed completely rather than leaving plain anchor text behind.
REMOVE_BULLETS_WITH_REDACTED_LINKS = True


# ==============================================================================
# PROCESSING LOGIC — GENERALLY NO NEED TO EDIT BELOW UNLESS CHANGING BEHAVIOUR
# ==============================================================================

def is_allowed_external_url(url: str) -> bool:
    """Returns True if an http(s) URL belongs to an approved public external domain."""
    match = re.match(r"^https?://([^/]+)", url.strip(), flags=re.IGNORECASE)
    if not match:
        return False
    host = match.group(1).lower()
    return any(host == d or host.endswith("." + d) for d in ALLOWED_EXTERNAL_DOMAINS)


def is_valid_local_target(rel_url: str, current_file_path: str) -> bool:
    """Checks whether a relative Markdown link resolves to a kept local file."""
    clean_rel = unquote(rel_url.split("#")[0].split("?")[0]).strip()
    if not clean_rel:
        return True

    # Block any link pointing to an excluded guidance file
    if "/guidance/" in clean_rel or clean_rel.startswith("guidance/"):
        target_basename = os.path.basename(clean_rel)
        if target_basename not in KEPT_GUIDANCE_FILES:
            return False

    resolved = os.path.normpath(
        os.path.join(os.path.dirname(current_file_path), clean_rel)
    )
    return os.path.exists(resolved)


def clean_markdown_content(content: str, file_path: str) -> str:
    """Applies text rewrites, link validation/redaction, and cleanup to a Markdown file."""

    # Step 1: Apply explicit sentence/phrase rewrites configured in TEXT_REWRITES
    for pattern, replacement in TEXT_REWRITES:
        content = re.sub(pattern, replacement, content, flags=re.MULTILINE)

    # Step 2: Inspect every Markdown link [anchor](target)
    def evaluate_link(match):
        anchor_text = match.group(1)
        target = match.group(2).strip()

        # Case A: External http(s) link
        if re.match(r"^https?://", target, flags=re.IGNORECASE):
            if is_allowed_external_url(target):
                return match.group(0)  # Keep public external documentation
            # Internal SharePoint / Confluence URL -> mark for redaction
            return f"__REDACTED_LINK__:{anchor_text}"

        # Case B: Relative local link (e.g. ./guidance/..., ./templates/..., ./Page.md)
        if is_valid_local_target(target, file_path):
            return match.group(0)  # Keep valid exported guidance/template/framework link
        return f"__REDACTED_LINK__:{anchor_text}"

    content = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", evaluate_link, content)

    # Step 3: Remove bullets that consisted solely of a redacted internal/excluded link
    if REMOVE_BULLETS_WITH_REDACTED_LINKS:
        content = re.sub(
            r"^\s*[-*+]\s*__REDACTED_LINK__:[^\n]*\n?",
            "",
            content,
            flags=re.MULTILINE,
        )

    # Step 4: For any remaining redacted links embedded inside prose, keep plain text only
    content = re.sub(r"__REDACTED_LINK__:([^\n\]]+)", r"\1", content)

    # Step 5: Strip any remaining "_(internal Confluence link)_" markers
    content = re.sub(r"\s*_\(internal Confluence link\)_", "", content)

    # Step 6: Clean up empty "#### Supporting guidance" headings if all bullets underneath were removed
    content = re.sub(
        r"\n#{2,4}\s+Supporting guidance:?\s*\n+(?=\n|$)",
        "\n",
        content,
        flags=re.IGNORECASE,
    )

    # Collapse 3+ consecutive blank lines down to 2
    content = re.sub(r"\n{3,}", "\n\n", content)
    return content.strip() + "\n"


def process_all_markdowns(root_dir: str = TARGET_DIR):
    """Walks TARGET_DIR and post-processes every .md file in place."""
    if not os.path.isdir(root_dir):
        raise SystemExit(f"ERROR: Directory '{root_dir}' not found.")

    updated_count = 0
    for root, _, files in os.walk(root_dir):
        for filename in sorted(files):
            if not filename.endswith(".md"):
                continue
            file_path = os.path.join(root, filename)
            with open(file_path, "r", encoding="utf-8") as f:
                original = f.read()

            cleaned = clean_markdown_content(original, file_path)
            if cleaned != original:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(cleaned)
                updated_count += 1
                print(f"Updated: {file_path}")
            else:
                print(f"No changes: {file_path}")

    print(f"\nDone. Post-processed {updated_count} Markdown file(s).")


if __name__ == "__main__":
    process_all_markdowns()