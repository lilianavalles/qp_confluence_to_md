from config import (
    GUIDANCE_PARENT_ID,
    GUIDANCE_SUBDIR,
    INCLUDE_GUIDANCE_PARENT_PAGE,
    KEPT_GUIDANCE_TITLES,
    NAV_FOLDER_PREFIX,
    NAV_SEED_TITLE,
    SEED_PAGE_ID,
    TEMPLATES_PARENT_ID,
    TEMPLATES_SUBDIR,
)
from confluence_client import get_child_pages, get_page_by_id
from exporter import (
    convert_and_clean_links,
    ensure_output_dirs,
    generate_mkdocs_nav,
    process_and_save_page,
)


def main():
    ensure_output_dirs()
    kept_guidance_lower = {t.strip().lower() for t in KEPT_GUIDANCE_TITLES}

    print("Discovering bounded Confluence pages...")

    # 1. Seed Page + direct children -> Root Folder
    if SEED_PAGE_ID:
        seed_data = get_page_by_id(SEED_PAGE_ID)
        if seed_data:
            process_and_save_page(seed_data, folder="")
            for child in get_child_pages(SEED_PAGE_ID):
                child_data = get_page_by_id(child["id"])
                if child_data:
                    process_and_save_page(child_data, folder="")

    # 2. Guidance Parent + filtered children -> Guidance Folder
    if GUIDANCE_PARENT_ID:
        if INCLUDE_GUIDANCE_PARENT_PAGE:
            guidance_parent = get_page_by_id(GUIDANCE_PARENT_ID)
            if guidance_parent:
                process_and_save_page(guidance_parent, folder=GUIDANCE_SUBDIR)

        for child in get_child_pages(GUIDANCE_PARENT_ID):
            child_title = child.get("title", "").strip().lower()
            if child_title in kept_guidance_lower:
                child_data = get_page_by_id(child["id"])
                if child_data:
                    process_and_save_page(child_data, folder=GUIDANCE_SUBDIR)
            else:
                print(
                    f"Skipping guidance page: {child.get('title')} (ID: {child.get('id')})"
                )

    # 3. Templates Parent + children -> Templates Folder
    if TEMPLATES_PARENT_ID:
        templates_parent = get_page_by_id(TEMPLATES_PARENT_ID)
        if templates_parent:
            process_and_save_page(
                templates_parent, folder=TEMPLATES_SUBDIR
            )

        for child in get_child_pages(TEMPLATES_PARENT_ID):
            child_data = get_page_by_id(child["id"])
            if child_data:
                process_and_save_page(child_data, folder=TEMPLATES_SUBDIR)

    convert_and_clean_links()
    generate_mkdocs_nav(
        seed_title=NAV_SEED_TITLE, folder_prefix=NAV_FOLDER_PREFIX
    )
    print("\nExport, scope confinement, and link cleanup completed successfully!")


if __name__ == "__main__":
    main()