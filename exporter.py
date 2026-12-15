import os
import re
from urllib.parse import unquote
import requests
from config import (
    GUIDANCE_SUBDIR,
    NAV_FOLDER_PREFIX,
    NAV_OUTPUT_PATH,
    NAV_SEED_TITLE,
    OUTPUT_DIR,
    TEMPLATE_PREFIX_PATTERN,
    TEMPLATE_SUFFIX,
    TEMPLATES_SUBDIR,
)
from markdown_converter import html_to_markdown

page_registry = {}


def ensure_output_dirs():
    """Creates output and subfolder directories if they do not already exist."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, TEMPLATES_SUBDIR), exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, GUIDANCE_SUBDIR), exist_ok=True)


def sanitize_filename(title):
    """Removes invalid filesystem characters from Confluence page titles."""
    return re.sub(r'[\\/*?:"<>|]', "-", title).strip()


def format_output_filename(title, folder=""):
    """Builds the output Markdown filename, transforming template names."""
    clean_title = sanitize_filename(title)
    if folder == TEMPLATES_SUBDIR:
        stripped_prefix = re.sub(TEMPLATE_PREFIX_PATTERN, "", clean_title)
        cleaned_base = re.sub(r"[_\s-]+$", "", stripped_prefix).strip()
        if not cleaned_base:
            cleaned_base = clean_title
        return f"{cleaned_base}{TEMPLATE_SUFFIX}.md"
    return f"{clean_title}.md"


def process_and_save_page(page_data, folder=""):
    """Converts Confluence HTML content to Markdown, saves it, and registers metadata."""
    page_id = page_data["id"]
    title = page_data["title"]
    file_name = format_output_filename(title, folder=folder)

    target_dir = os.path.join(OUTPUT_DIR, folder) if folder else OUTPUT_DIR
    file_path = os.path.join(target_dir, file_name)

    html_body = (
        page_data.get("body", {}).get("storage", {}).get("value", "")
    )
    markdown_body = html_to_markdown(html_body, title=title)
    md_content = f"# {title}\n\n{markdown_body}"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    page_info = {"filename": file_name, "folder": folder, "title": title}
    page_registry[str(page_id)] = page_info
    page_registry[title] = page_info
    page_registry[title.lower()] = page_info

    print(f"Saved [{folder or 'root'}]: {file_path}")
    return file_path


def convert_and_clean_links():
    """Rewrites in-scope Confluence links to relative paths and removes out-of-scope link markers."""
    print(
        "\nProcessing links: rewriting in-scope links, cleaning out-of-scope Confluence links..."
    )

    for root, _, files in os.walk(OUTPUT_DIR):
        for file_name in files:
            if not file_name.endswith(".md"):
                continue

            file_path = os.path.join(root, file_name)
            rel_dir = os.path.relpath(root, OUTPUT_DIR)
            current_folder = "" if rel_dir == "." else rel_dir

            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            def process_link(match):
                anchor_text = match.group(1)
                url = match.group(2)

                if "nhsd-confluence.digital.nhs.uk" not in url:
                    return match.group(0)

                target_info = None
                id_match = re.search(r"/pages/(\d+)/", url)
                if id_match:
                    target_info = page_registry.get(id_match.group(1))

                if not target_info:
                    display_match = re.search(
                        r"/display/[^/]+/([^?\s#)]+)", url
                    )
                    if display_match:
                        raw_target = unquote(display_match.group(1)).replace(
                            "+", " "
                        )
                        target_info = page_registry.get(
                            raw_target
                        ) or page_registry.get(raw_target.lower())

                if target_info:
                    target_folder = target_info["folder"]
                    target_file = target_info["filename"]

                    if current_folder == target_folder:
                        rel_path = f"./{target_file}"
                    elif current_folder == "" and target_folder:
                        rel_path = f"./{target_folder}/{target_file}"
                    elif current_folder and target_folder == "":
                        rel_path = f"../{target_file}"
                    else:
                        rel_path = f"../{target_folder}/{target_file}"

                    quoted_path = requests.utils.quote(rel_path, safe="./")
                    return f"[{anchor_text}]({quoted_path})"

                return anchor_text

            pattern = r"\[([^\]]+)\]\((https?://[^\s)]+)\)"
            updated_content = re.sub(pattern, process_link, content)
            updated_content = re.sub(
                r"\s*_\(internal Confluence link\)_", "", updated_content
            )

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(updated_content)


def generate_mkdocs_nav(
    seed_title=NAV_SEED_TITLE, folder_prefix=NAV_FOLDER_PREFIX
):
    """Generates a hierarchical MkDocs navigation YAML snippet from exported files."""
    print("\nGenerating MkDocs navigation snippet...")
    nav_lines = ["nav:", "  - Quality Framework:"]

    seed_filename = format_output_filename(seed_title, folder="")
    nav_lines.append(
        f"    - Quality Framework: {folder_prefix}/{seed_filename}"
    )

    root_files = []
    guidance_files = []
    template_files = []

    if os.path.exists(OUTPUT_DIR):
        for filename in os.listdir(OUTPUT_DIR):
            if filename.endswith(".md") and filename != seed_filename:
                root_files.append(filename)

    g_dir = os.path.join(OUTPUT_DIR, GUIDANCE_SUBDIR)
    if os.path.exists(g_dir):
        for filename in os.listdir(g_dir):
            if filename.endswith(".md"):
                guidance_files.append(filename)

    t_dir = os.path.join(OUTPUT_DIR, TEMPLATES_SUBDIR)
    if os.path.exists(t_dir):
        for filename in os.listdir(t_dir):
            if filename.endswith(".md"):
                template_files.append(filename)

    root_files.sort()
    guidance_files.sort()
    template_files.sort()

    for f in root_files:
        title = os.path.splitext(f)[0]
        nav_lines.append(f"    - {title}: {folder_prefix}/{f}")

    if guidance_files:
        nav_lines.append("  - Guidance:")
        for f in guidance_files:
            title = os.path.splitext(f)[0]
            nav_lines.append(
                f"    - {title}: {folder_prefix}/{GUIDANCE_SUBDIR}/{f}"
            )

    if template_files:
        nav_lines.append("  - Templates:")
        for f in template_files:
            title = os.path.splitext(f)[0]
            nav_lines.append(
                f"    - {title}: {folder_prefix}/{TEMPLATES_SUBDIR}/{f}"
            )

    with open(NAV_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(nav_lines))

    print(f"MkDocs navigation snippet saved to '{NAV_OUTPUT_PATH}'!")