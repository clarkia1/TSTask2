import os, json, argparse, datetime, yaml
from typing import List, Dict, Any
from parsing import download_and_unzip, pdf_to_html, parse_html_to_sections
from classify import categorize
from schemas import Item, ExportBundle
import trace_api

def build_items_for_document(doc_title: str, doc_url: str, sections: List[Dict[str, Any]], cfg: Dict[str,Any]) -> Item:
    T = cfg["types"]
    F = cfg["fields"]
    # Root item = Spec Document
    root = Item(
        title=doc_title,
        type=T["spec_document"],
        fields={
            F["doc_id"]: doc_title,
            F["source_url"]: doc_url,
            F["last_updated"]: datetime.datetime.utcnow().isoformat() + "Z",
        },
        children=[]
    )

    # Build chapters and categorize inner content (very simplified: create a child item per section)
    for s in sections:
        chapter_item = Item(
            title=s["title"],
            type=T["spec_chapter"],
            fields={
                F["section"]: s.get("path",""),
                F["content"]: s.get("html",""),
            },
            children=[]
        )

        # Simple categorization pass: split HTML into paragraphs and classify each
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(s.get("html",""), "lxml")
        paras = [p.get_text(" ", strip=True) for p in soup.find_all(["p","li"]) if p.get_text(strip=True)]
        # Fallback: if no p/li found, treat all text as one block
        if not paras:
            text = soup.get_text(" ", strip=True)
            if text:
                paras = [text]

        for text in paras:
            cat = categorize(text, heading_path=s.get("path",""))
            cat_type = {
                "informational": T["informational"],
                "term": T["term"],
                "reference": T["reference"],
                "functional_req": T["functional_req"],
                "performance_req": T["performance_req"],
                "architecture_req": T["architecture_req"],
                "constraint": T["constraint"],
            }[cat]
            child = Item(
                title=text[:80] + ("…" if len(text) > 80 else ""),
                type=cat_type,
                fields={
                    F["content"]: text,
                    F["category"]: cat,
                    F["section"]: s.get("path",""),
                },
                children=[]
            )
            chapter_item.children.append(child)

        root.children.append(chapter_item)

    return root

def main():
    parser = argparse.ArgumentParser(description="3GPP → Trace.Space ingestion")
    parser.add_argument("--urls", type=str, default="urls.txt", help="Path to text file with 3GPP zip URLs")
    parser.add_argument("--work", type=str, default="workdir", help="Work directory for downloads and temp files")
    parser.add_argument("--out", type=str, default="output/export_trace_items.json", help="Output JSON path")
    parser.add_argument("--push", action="store_true", help="Also push to Trace.Space via REST API")
    args = parser.parse_args()

    with open("config.yaml","r",encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    os.makedirs(args.work, exist_ok=True)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    with open(args.urls,"r",encoding="utf-8") as f:
        urls = [ln.strip() for ln in f if ln.strip()]

    items = []
    for url in urls:
        print(f"[+] Processing {url}")
        pdf = download_and_unzip(url, args.work)
        html = pdf_to_html(pdf, work_dir=args.work)
        # Derive doc title from filename
        doc_title = os.path.splitext(os.path.basename(pdf))[0]
        sections = parse_html_to_sections(html)
        doc_item = build_items_for_document(doc_title, url, sections, cfg)
        items.append(doc_item)

    bundle = ExportBundle(items=items, types=[{"name": v} for v in cfg["types"].values()])
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(bundle.to_dict(), f, ensure_ascii=False, indent=2)
    print(f"[✓] Wrote {args.out}")

    if args.push:
        # Ensure types exist
        type_names = list(cfg["types"].values())
        trace_api.ensure_types(type_names)
        # Flatten hierarchy to a payload your instance accepts; here we keep it simple and assume the API
        # can accept our nested shape. If not, modify to POST chapters and child items separately.
        # Most APIs expect one level at a time with parent IDs; adapt as needed.
        payload = [i.to_dict() for i in items]
        try:
            res = trace_api.post_items_many(payload)
            print("[✓] Push result:", res)
        except Exception as e:
            print("[!] Push failed:", e)

if __name__ == "__main__":
    main()
