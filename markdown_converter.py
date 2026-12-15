import re
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from config import BASE_URL, SPACE_KEY

STATUS_COLOURS = {
    "green": "background-color:#dff0d8;color:#3c763d",
    "yellow": "background-color:#fcf8e3;color:#8a6d3b",
    "red": "background-color:#f2dede;color:#a94442",
    "blue": "background-color:#d9edf7;color:#31708f",
    "grey": "background-color:#e2e3e5;color:#383d41",
}

# Plain-text references to guidance pages that are no longer exported.
# Add or adjust entries here as you review the generated Markdown.
EXCLUDED_GUIDANCE_REPLACEMENTS = {
    "DPIA Guidance": "data protection impact assessment",
    "Data Quality Guidance": "data quality",
    "IG Guidance": "information governance",
    "IG Resources": "information governance resources",
    "Legality, Ethics, Fairness & Safety Resources": "legality, ethics, fairness and safety resources",
    "Model Quality Assurance and Business Critical Models": "model quality assurance and business-critical models",
    "SLA guidance": "service level agreement guidance",
    "Technology Readiness Levels (TRLs) Guide": "technology readiness levels (TRLs)",
}


def preprocess_confluence_html(html_content):
    """Converts internal Confluence XHTML macros and link elements into standard HTML."""
    soup = BeautifulSoup(html_content, "html.parser")

    for cell in soup.find_all(["td", "th"]):
        cell.attrs.pop("colspan", None)
        cell.attrs.pop("rowspan", None)

    for macro in soup.find_all(["ac:structured-macro", "structured-macro"]):
        macro_name = macro.get("ac:name", macro.get("name", ""))

        if macro_name == "expand":
            title_param = macro.find(
                ["ac:parameter", "parameter"], attrs={"ac:name": "title"}
            )
            if not title_param:
                title_param = macro.find(
                    ["ac:parameter", "parameter"], attrs={"name": "title"}
                )
            title_text = (
                title_param.get_text(strip=True) if title_param else "Details"
            )
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            details = soup.new_tag("details")
            summary = soup.new_tag("summary")
            summary.string = title_text
            details.append(summary)
            if body_el:
                for child in list(body_el.children):
                    details.append(
                        child.extract() if hasattr(child, "extract") else child
                    )
            macro.replace_with(details)

        elif macro_name in ("tip", "info", "warning", "note"):
            title_param = macro.find(
                ["ac:parameter", "parameter"], attrs={"ac:name": "title"}
            )
            if not title_param:
                title_param = macro.find(
                    ["ac:parameter", "parameter"], attrs={"name": "title"}
                )
            title_text = (
                title_param.get_text(strip=True)
                if title_param
                else macro_name.capitalize()
            )
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            wrapper = soup.new_tag("blockquote")
            label = soup.new_tag("strong")
            label.string = f"{title_text}: "
            first_p = soup.new_tag("p")
            first_p.append(label)
            wrapper.append(first_p)
            if body_el:
                for child in list(body_el.children):
                    wrapper.append(
                        child.extract() if hasattr(child, "extract") else child
                    )
            macro.replace_with(wrapper)

        elif macro_name == "status":
            title_param = macro.find(
                ["ac:parameter", "parameter"], attrs={"ac:name": "title"}
            )
            if not title_param:
                title_param = macro.find(
                    ["ac:parameter", "parameter"], attrs={"name": "title"}
                )
            colour_param = macro.find(
                ["ac:parameter", "parameter"], attrs={"ac:name": "colour"}
            )
            if not colour_param:
                colour_param = macro.find(
                    ["ac:parameter", "parameter"], attrs={"name": "colour"}
                )
            title_text = (
                title_param.get_text(strip=True) if title_param else ""
            )
            colour_text = (
                colour_param.get_text(strip=True) if colour_param else ""
            ).lower()
            display = title_text or colour_text or ""
            if display and colour_text:
                macro.replace_with(f"%%STATUS:{colour_text}:{display}%%")
            else:
                macro.replace_with(display)

        elif macro_name == "view-file":
            attachment = macro.find(["ri:attachment", "attachment"])
            filename = ""
            if attachment:
                filename = attachment.get(
                    "ri:filename", attachment.get("filename", "")
                )
            if filename:
                macro.replace_with(f"[Attached: {filename}]")
            else:
                macro.replace_with("")

        elif macro_name == "panel":
            title_param = macro.find(
                ["ac:parameter", "parameter"], attrs={"ac:name": "title"}
            )
            if not title_param:
                title_param = macro.find(
                    ["ac:parameter", "parameter"], attrs={"name": "title"}
                )
            title_text = (
                title_param.get_text(strip=True) if title_param else ""
            )
            body_el = macro.find(["ac:rich-text-body", "rich-text-body"])
            wrapper = soup.new_tag("div")
            if title_text:
                heading = soup.new_tag("h4")
                heading.string = title_text
                wrapper.append(heading)
            if body_el:
                for child in list(body_el.children):
                    wrapper.append(
                        child.extract() if hasattr(child, "extract") else child
                    )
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
            body_el = task.find(["ac:task-body", "task-body"])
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
        link_text_el = ac_link.find(
            [
                "ac:plain-text-link-body",
                "ac:link-body",
                "plain-text-link-body",
                "link-body",
            ]
        )

        page_title = None
        if ri_page and ri_page.has_attr("ri:content-title"):
            page_title = ri_page["ri:content-title"]
        elif ri_page and ri_page.has_attr("content-title"):
            page_title = ri_page["content-title"]

        display_text = (
            link_text_el.get_text(strip=True) if link_text_el else page_title
        )

        if display_text and page_title:
            href = (
                f"{BASE_URL}/display/{SPACE_KEY}/{page_title.replace(' ', '+')}"
            )
            clean_link = soup.new_tag("a", href=href)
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
        for prefix in [
            f"# {title_stripped}\n",
            f"# **{title_stripped}**\n",
            title_stripped,
        ]:
            if text.startswith(prefix):
                text = text[len(prefix) :].lstrip("\n")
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

    # 10. Fix sub-bullet indentation: 2 spaces -> 4 spaces for MkDocs
    text = re.sub(r"^( {2})([-*+] )", r"    \2", text, flags=re.MULTILINE)

    # 7. Fix empty table headers
    def fix_empty_table_headers(src):
        table_pattern = re.compile(
            r"^(\|[^\n]*\|)\n(\|[\s:-]+\|)\n(\|[^\n]*\|)",
            re.MULTILINE,
        )

        def replace_table(m):
            header_row = m.group(1)
            separator = m.group(2)
            first_data = m.group(3)
            cells = [c.strip() for c in header_row.split("|")[1:-1]]
            if all(c == "" or c.isspace() for c in cells):
                return f"{first_data}\n{separator}"
            return m.group(0)

        return table_pattern.sub(replace_table, src)

    text = fix_empty_table_headers(text)

    # 9. Remove backslashes from empty table cells
    text = re.sub(r"\| \\ (?=\|)", "|   ", text)

    # 2. Replace escaped asterisks with bullet markers
    text = re.sub(r"\\\* ", "- ", text)

    # 4. Convert + separators to line breaks in table cells
    def convert_plus_in_tables(m):
        return re.sub(r" \+ (?=[A-Z\*\[])", r"<br>- ", m.group(0))

    text = re.sub(r"^\|.*\|$", convert_plus_in_tables, text, flags=re.MULTILINE)

    # 3. Fix broken italic underscores
    text = re.sub(r"(?<!\w)_ (\S)", r"_\1", text)
    text = re.sub(r"(\S) _(?!\w)", r"\1_", text)

    # 5. Fix broken bold from escaped asterisks
    text = re.sub(r"\*\*([A-Za-z])\\\*\\\*\*\*", r"**\1", text)
    text = text.replace("\\*\\*", "**")

    # 5b. Merge adjacent bold markers
    text = re.sub(r"\*\*\*\*", "", text)

    # 8. Convert raw inline URLs
    text = re.sub(
        r"(\w[\w\s]+?)\s*\(<(https?://[^>]+)>\)",
        r"[\1](\2)",
        text,
    )

    # 12. Strip $...$ Confluence macro remnants
    text = re.sub(r"\$([^$]+)\$", r"\1", text)

    # 13. Convert status badge placeholders to inline HTML
    def replace_status(m):
        colour, label = m.group(1), m.group(2)
        style = STATUS_COLOURS.get(colour, "")
        if style:
            return (
                f'<span style="{style};padding:2px 8px;'
                f'border-radius:4px;font-weight:bold">{label}</span>'
            )
        return label

    text = re.sub(r"%%STATUS:(\w+):(.+?)%%", replace_status, text)

    # Remove any literal "_(internal Confluence link)_" placeholders
    text = re.sub(r"\s*_\(internal Confluence link\)_", "", text)

    # Replace plain-text mentions of removed guidance docs outside Markdown links
    for old_phrase, new_phrase in EXCLUDED_GUIDANCE_REPLACEMENTS.items():
        text = re.sub(
            rf"(?<!\[)\b{re.escape(old_phrase)}\b(?![^\[]*\]\()",
            new_phrase,
            text,
        )

    # 11. Ensure blank lines between consecutive paragraph-like lines
    lines = text.split("\n")
    result = []
    for i, line in enumerate(lines):
        result.append(line)
        if (
            i + 1 < len(lines)
            and line.strip()
            and lines[i + 1].strip()
            and not line.strip().startswith(
                ("#", "|", "-", "*", "+", ">", "---")
            )
            and not lines[i + 1].strip().startswith(
                ("#", "|", "-", "*", "+", ">", "---")
            )
            and not line.strip().startswith("  ")
            and not lines[i + 1].strip().startswith("  ")
        ):
            result.append("")
    text = "\n".join(result)

    return text


def html_to_markdown(html_body, title=""):
    """Preprocesses Confluence HTML, converts to Markdown, and post-processes."""
    cleaned_html = preprocess_confluence_html(html_body)
    markdown_body = md(
        cleaned_html, heading_style="ATX", strip=["script", "style"]
    )
    return postprocess_markdown(markdown_body, title)