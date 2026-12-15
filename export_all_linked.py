import os
import re
import requests
from urllib.parse import unquote
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("CONFLUENCE_BASE_URL", "https://nhsd-confluence.digital.nhs.uk").rstrip("/")
TOKEN = os.getenv("CONFLUENCE_API_TOKEN")
if not TOKEN:
    raise SystemExit("ERROR: CONFLUENCE_API_TOKEN not set. Create a .env file or export it.")
SPACE_KEY = os.getenv("CONFLUENCE_SPACE_KEY", "DAT")

# --- CONFIGURE HERE ---
OUTPUT_DIR = "./qaf"
TEMPLATES_SUBDIR = "templates"
GUIDANCE_SUBDIR = "guidance"

SEED_PAGE_ID = "465639889"           # DS Quality Framework (Root level)
TEMPLATES_PARENT_ID = "1532337490"             # Set if bounding templates by parent ID
GUIDANCE_PARENT_ID = "1429693086"      # Quality Framework Guides page ID

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, TEMPLATES_SUBDIR), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, GUIDANCE_SUBDIR), exist_ok=True)

page_registry = {}
allowed_page_ids = set()

def sanitize_filename(title):
    """Removes invalid filesystem characters from Confluence page titles."""
    return re.sub(r'[\\/*?:"<>|]', "-", title).strip()

def get_page_by_id(page_id):
    """Fetches a specific Confluence page's storage format and details using its ID."""
    url = f"{BASE_URL}/rest/api/content/{page_id}?expand=body.storage"
    res = requests.get(url, headers=headers)
    if res.status_code == 200:
        return res.json()
    print(f"WARNING: Failed to fetch page {page_id} — HTTP {res.status_code}: {res.text[:200]}")
    return None

def get_child_pages(parent_id):
    """Retrieves all direct child pages for a given Confluence parent ID."""
    url = f"{BASE_URL}/rest/api/content/{parent_id}/child/page"
    res = requests.get(url, headers=headers)
    if res.status_code == 200:
        return res.json().get("results", [])
    print(f"WARNING: Failed to fetch children of {parent_id} — HTTP {res.status_code}: {res.text[:200]}")
    return []

def preprocess_confluence_html(html_content):
    """Converts internal Confluence XHTML macros and link elements into standard HTML."""
    soup = BeautifulSoup(html_content, "html.parser")

    for cell in soup.find_all(["td", "th"]):
        cell.attrs.pop("colspan", None)
        cell.attrs.pop("rowspan", None)

    for macro in soup.find_all(["ac:structured-macro", "structured-macro"]):
        macro_name = macro.get("ac:name", macro.get("name", ""))

        if macro_name == "expand":
            title_param = macro.find(["ac:parameter", "parameter"], attrs={"ac:name": "title"})
            if not title_param:
                title_param = macro.find(["ac:parameter", "parameter"], attrs={"name": "title"})
            title_text = title_param.get_text(strip=True) if title_param else "Details"
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            details = soup.new_tag("details")
            summary = soup.new_tag("summary")
            summary.string = title_text
            details.append(summary)
            if body_el:
                for child in list(body_el.children):
                    details.append(child.extract() if hasattr(child, 'extract') else child)
            macro.replace_with(details)

        elif macro_name in ("tip", "info", "warning", "note"):
            title_param = macro.find(["ac:parameter", "parameter"], attrs={"ac:name": "title"})
            if not title_param:
                title_param = macro.find(["ac:parameter", "parameter"], attrs={"name": "title"})
            title_text = title_param.get_text(strip=True) if title_param else macro_name.capitalize()
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            wrapper = soup.new_tag("blockquote")
            label = soup.new_tag("strong")
            label.string = f"{title_text}: "
            first_p = soup.new_tag("p")
            first_p.append(label)
            wrapper.append(first_p)
            if body_el:
                for child in list(body_el.children):
                    wrapper.append(child.extract() if hasattr(child, 'extract') else child)
            macro.replace_with(wrapper)

        elif macro_name == "status":
            title_param = macro.find(["ac:parameter", "parameter"], attrs={"ac:name": "title"})
            if not title_param:
                title_param = macro.find(["ac:parameter", "parameter"], attrs={"name": "title"})
            colour_param = macro.find(["ac:parameter", "parameter"], attrs={"ac:name": "colour"})
            if not colour_param:
                colour_param = macro.find(["ac:parameter", "parameter"], attrs={"name": "colour"})
            title_text = title_param.get_text(strip=True) if title_param else ""
            colour_text = (colour_param.get_text(strip=True) if colour_param else "").lower()
            display = title_text or colour_text or ""
            if display and colour_text:
                macro.replace_with(f"%%STATUS:{colour_text}:{display}%%")
            else:
                macro.replace_with(display)

        elif macro_name == "view-file":
            attachment = macro.find(["ri:attachment", "attachment"])
            filename = ""
            if attachment:
                filename = attachment.get("ri:filename", attachment.get("filename", ""))
            if filename:
                macro.replace_with(f"[Attached: {filename}]")
            else:
                macro.replace_with("")

        elif macro_name == "panel":
            title_param = macro.find(["ac:parameter", "parameter"], attrs={"ac:name": "title"})
            if not title_param:
                title_param = macro.find(["ac:parameter", "parameter"], attrs={"name": "title"})
            title_text = title_param.get_text(strip=True) if title_param else ""
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            wrapper = soup.new_tag("div")
            if title_text:
                heading = soup.new_tag("h4")
                heading.string = title_text
                wrapper.append(heading)
            if body_el:
                for child in list(body_el.children):
                    wrapper.append(child.extract() if hasattr(child, 'extract') else child)
            macro.replace_with(wrapper)

        else:
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            if body_el:
                macro.replace_with(body_el)
            else:
                macro.decompose()

    for task_list in soup.find_all(["ac:task-list", "task-list"]):
        items = []
        for task in task_list.find_all(["ac:task", "task"]):
            status_el = task.find(["ac:task-status", "task-status"])
            body_el = task.find(["ac:task-body", "task-body"])
            status = status_el.get_text(strip=True) if status_el else "incomplete"
            body_text = body_el.get_text(strip=True) if body_el else ""
            if body_text:
                items.append(body_text)
        replacement = soup.new_tag("span")
        for i, item in enumerate(items):
            if i > 0:
                replacement.append(soup.new_tag("br"))
            replacement.append(item)
        task_list.replace_with(replacement)

    for ac_link in soup.find_all(["ac:link", "link"]):
        ri_attachment = ac_link.find(["ri:attachment", "attachment"])
        if ri_attachment:
            ac_link.decompose()
            continue

        ri_page = ac_link.find(["ri:page", "page"])
        link_text_el = ac_link.find(["ac:plain-text-link-body", "ac:link-body", "plain-text-link-body", "link-body"])

        page_title = None
        if ri_page and ri_page.has_attr("ri:content-title"):
            page_title = ri_page["ri:content-title"]
        elif ri_page and ri_page.has_attr("content-title"):
            page_title = ri_page["content-title"]

        display_text = link_text_el.get_text(strip=True) if link_text_el else page_title

        if display_text and page_title:
            clean_link = soup.new_tag("a", href=f"{BASE_URL}/display/{SPACE_KEY}/{page_title.replace(' ', '+')}")
            clean_link.string = display_text
            ac_link.replace_with(clean_link)
        elif display_text:
            ac_link.replace_with(display_text)

    return str(soup)

def postprocess_markdown(text, title=""):
    """Cleans up systematic formatting issues produced by markdownify."""

    # 6. Strip duplicate/mashed title from body
    if title:
        title_stripped = title.strip()
        for prefix in [f"# {title_stripped}\n", f"# **{title_stripped}**\n", title_stripped]:
            if text.startswith(prefix):
                text = text[len(prefix):].lstrip("\n")
                break
        words = title_stripped.split()
        slug = "".join(words)
        text = re.sub(
            rf"^#+\s*{re.escape(slug)}\s*\n",
            "",
            text,
            flags=re.MULTILINE,
        )
        for end in range(len(words) - 1, 0, -1):
            prefix = "".join(words[:end])
            if len(prefix) > 3:
                text = re.sub(
                    rf"^(#+)\s*{re.escape(prefix)}(?=[A-Z])",
                    r"\1 ",
                    text,
                    flags=re.MULTILINE,
                )

    # 1. Demote all headings by one level (so prepended title is the only H1)
    def demote_heading(m):
        return "#" + m.group(0)
    text = re.sub(r"^(#{1,5})\s", demote_heading, text, flags=re.MULTILINE)

    # 10. Fix sub-bullet indentation: 2 spaces → 4 spaces for MkDocs
    text = re.sub(r"^( {2})([-*+] )", r"    \2", text, flags=re.MULTILINE)

    # 7. Fix empty table headers: if header row is all empty/whitespace cells,
    #    and the first data row has bold content, swap them
    def fix_empty_table_headers(text):
        table_pattern = re.compile(
            r"^(\|[^\n]*\|)\n(\|[\s:-]+\|)\n(\|[^\n]*\|)",
            re.MULTILINE
        )
        def replace_table(m):
            header_row = m.group(1)
            separator = m.group(2)
            first_data = m.group(3)
            cells = [c.strip() for c in header_row.split("|")[1:-1]]
            if all(c == "" or c.isspace() for c in cells):
                return f"{first_data}\n{separator}"
            return m.group(0)
        return table_pattern.sub(replace_table, text)
    text = fix_empty_table_headers(text)

    # 9. Remove backslashes from empty table cells (| \ | → |   |)
    text = re.sub(r"\| \\ (?=\|)", "|   ", text)

    # 2. Replace escaped asterisks with bullet markers (\* → -)
    text = re.sub(r"\\\* ", "- ", text)

    # 4. Convert + separators to line breaks in table cells
    def convert_plus_in_tables(m):
        return re.sub(r" \+ (?=[A-Z\*\[])", r"<br>- ", m.group(0))
    text = re.sub(r"^\|.*\|$", convert_plus_in_tables, text, flags=re.MULTILINE)

    # 3. Fix broken italic underscores (space between _ and text)
    text = re.sub(r"(?<!\w)_ (\S)", r"_\1", text)
    text = re.sub(r"(\S) _(?!\w)", r"\1_", text)

    # 5. Fix broken bold from escaped asterisks
    text = re.sub(r"\*\*([A-Za-z])\\\*\\\*\*\*", r"**\1", text)
    text = text.replace("\\*\\*", "**")

    # 5b. Merge adjacent bold markers (**X****Y** → **XY**)
    text = re.sub(r"\*\*\*\*", "", text)

    # 8. Convert raw inline URLs: text (<https://url>) → [text](url)
    text = re.sub(
        r"(\w[\w\s]+?)\s*\(<(https?://[^>]+)>\)",
        r"[\1](\2)",
        text
    )

    # 12. Strip $...$ Confluence macro remnants
    text = re.sub(r"\$([^$]+)\$", r"\1", text)

    # 13. Convert status badge placeholders to inline HTML
    status_colours = {
        "green": "background-color:#dff0d8;color:#3c763d",
        "yellow": "background-color:#fcf8e3;color:#8a6d3b",
        "red": "background-color:#f2dede;color:#a94442",
        "blue": "background-color:#d9edf7;color:#31708f",
        "grey": "background-color:#e2e3e5;color:#383d41",
    }
    def replace_status(m):
        colour, label = m.group(1), m.group(2)
        style = status_colours.get(colour, "")
        if style:
            return (f'<span style="{style};padding:2px 8px;'
                    f'border-radius:4px;font-weight:bold">{label}</span>')
        return label
    text = re.sub(r"%%STATUS:(\w+):(.+?)%%", replace_status, text)

    # 11. Ensure blank lines between consecutive paragraph-like lines
    #     (lines that aren't list items, table rows, headings, or blank)
    lines = text.split("\n")
    result = []
    for i, line in enumerate(lines):
        result.append(line)
        if (i + 1 < len(lines)
            and line.strip()
            and lines[i + 1].strip()
            and not line.strip().startswith(("#", "|", "-", "*", "+", ">", "---"))
            and not lines[i + 1].strip().startswith(("#", "|", "-", "*", "+", ">", "---"))
            and not line.strip().startswith("  ")
            and not lines[i + 1].strip().startswith("  ")):
            result.append("")
    text = "\n".join(result)

    return text


def process_and_save_page(page_data, folder=""):
    """Converts Confluence HTML content to Markdown, saves it to the appropriate subfolder, and registers metadata."""
    page_id = page_data["id"]
    title = page_data["title"]
    clean_title = sanitize_filename(title)
    file_name = f"{clean_title}.md"
    
    target_dir = os.path.join(OUTPUT_DIR, folder) if folder else OUTPUT_DIR
    file_path = os.path.join(target_dir, file_name)

    html_body = page_data.get("body", {}).get("storage", {}).get("value", "")
    cleaned_html = preprocess_confluence_html(html_body)
    markdown_body = md(cleaned_html, heading_style="ATX", strip=['script', 'style'])
    markdown_body = postprocess_markdown(markdown_body, title)

    md_content = f"# {title}\n\n{markdown_body}"
    
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    page_info = {"filename": file_name, "folder": folder, "title": title}
    page_registry[str(page_id)] = page_info
    page_registry[title] = page_info
    page_registry[title.lower()] = page_info
    
    print(f"Saved [{folder or 'root'}]: {file_path}")
    return file_path

# --- SCOPE DISCOVERY ---
print("Discovering bounded Confluence pages...")

# 1. Seed Page + its direct children -> Root Folder
if SEED_PAGE_ID:
    seed_data = get_page_by_id(SEED_PAGE_ID)
    if seed_data:
        process_and_save_page(seed_data, folder="")
        allowed_page_ids.add(SEED_PAGE_ID)
        
        for child in get_child_pages(SEED_PAGE_ID):
            child_data = get_page_by_id(child["id"])
            if child_data:
                process_and_save_page(child_data, folder="")
                allowed_page_ids.add(child["id"])

# 2. Guidance Parent + its children -> Guidance Folder
if GUIDANCE_PARENT_ID:
    guidance_parent = get_page_by_id(GUIDANCE_PARENT_ID)
    if guidance_parent:
        process_and_save_page(guidance_parent, folder=GUIDANCE_SUBDIR)
        allowed_page_ids.add(GUIDANCE_PARENT_ID)
        
        for child in get_child_pages(GUIDANCE_PARENT_ID):
            child_data = get_page_by_id(child["id"])
            if child_data:
                process_and_save_page(child_data, folder=GUIDANCE_SUBDIR)
                allowed_page_ids.add(child["id"])

# 3. Templates Parent + its children -> Templates Folder
if TEMPLATES_PARENT_ID:
    templates_parent = get_page_by_id(TEMPLATES_PARENT_ID)
    if templates_parent:
        process_and_save_page(templates_parent, folder=TEMPLATES_SUBDIR)
        allowed_page_ids.add(TEMPLATES_PARENT_ID)
        
        for child in get_child_pages(TEMPLATES_PARENT_ID):
            child_data = get_page_by_id(child["id"])
            if child_data:
                process_and_save_page(child_data, folder=TEMPLATES_SUBDIR)
                allowed_page_ids.add(child["id"])

# --- LINK CONVERSION & CLEANUP ---
def convert_and_clean_links():
    """Scans exported Markdown files, updates in-scope Confluence links to relative local paths, and strips out-of-scope Confluence links."""
    print("\nProcessing links: rewriting in-scope links, stripping out-of-scope Confluence links...")
    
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
                
                is_confluence = "nhsd-confluence.digital.nhs.uk" in url
                
                if not is_confluence:
                    return match.group(0) # Keep external links untouched
                
                target_info = None
                id_match = re.search(r'/pages/(\d+)/', url)
                if id_match:
                    page_id = id_match.group(1)
                    target_info = page_registry.get(page_id)
                else:
                    display_match = re.search(r'/display/[^/]+/([^?\s#)]+)', url)
                    if display_match:
                        raw_target = unquote(display_match.group(1)).replace("+", " ")
                        target_info = page_registry.get(raw_target) or page_registry.get(raw_target.lower())
                
                if not target_info:
                    display_match_title = re.search(r'/display/[^/]+/([^?\s#)]+)', url)
                    if display_match_title:
                        raw_target = unquote(display_match_title.group(1)).replace("+", " ")
                        target_info = page_registry.get(raw_target) or page_registry.get(raw_target.lower())

                if target_info:
                    target_folder = target_info["folder"]
                    target_file = target_info["filename"]

                    if current_folder == target_folder:
                        rel_path = f"./{target_file}"
                    elif current_folder == "" and target_folder == TEMPLATES_SUBDIR:
                        rel_path = f"./{TEMPLATES_SUBDIR}/{target_file}"
                    elif current_folder == "" and target_folder == GUIDANCE_SUBDIR:
                        rel_path = f"./{GUIDANCE_SUBDIR}/{target_file}"
                    elif current_folder == TEMPLATES_SUBDIR and target_folder == "":
                        rel_path = f"../{target_file}"
                    elif current_folder == GUIDANCE_SUBDIR and target_folder == "":
                        rel_path = f"../{target_file}"
                    else:
                        rel_path = f"../{target_folder}/{target_file}"

                    return f"[{anchor_text}]({requests.utils.quote(rel_path, safe='./')})"
                else:
                    return f"{anchor_text} _(internal Confluence link)_"

            pattern = r"\[([^\]]+)\]\((https?://[^\s)]+)\)"
            updated_content = re.sub(pattern, process_link, content)

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(updated_content)

convert_and_clean_links()

# --- NAV GENERATION ---
def generate_mkdocs_nav(seed_title, folder_prefix="qaf"):
    """Generates a hierarchical MkDocs navigation YAML snippet based on exported folders and files."""
    print("\nGenerating MkDocs navigation snippet...")
    nav_lines = ["nav:", "  - Quality Framework:"]
    
    seed_filename = f"{sanitize_filename(seed_title)}.md"
    nav_lines.append(f"    - Quality Framework: {folder_prefix}/{seed_filename}")
    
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
            nav_lines.append(f"    - {title}: {folder_prefix}/{GUIDANCE_SUBDIR}/{f}")
            
    if template_files:
        nav_lines.append("  - Templates:")
        for f in template_files:
            title = os.path.splitext(f)[0]
            nav_lines.append(f"    - {title}: {folder_prefix}/{TEMPLATES_SUBDIR}/{f}")
            
    snippet_path = "generated_nav.yml"
    with open(snippet_path, "w", encoding="utf-8") as f:
        f.write("\n".join(nav_lines))
        
    print(f"MkDocs navigation snippet saved to '{snippet_path}'!")

generate_mkdocs_nav("DS Quality Framework", folder_prefix="qaf")
print("\nExport, scope confinement, and link cleanup completed successfully!")