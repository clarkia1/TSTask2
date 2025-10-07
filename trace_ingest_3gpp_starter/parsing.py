import os, re, tempfile, zipfile, subprocess, shutil
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
import requests

def download_and_unzip(url: str, out_dir: str) -> str:
    os.makedirs(out_dir, exist_ok=True)
    local_zip = os.path.join(out_dir, os.path.basename(url))
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(local_zip, "wb") as f:
            for chunk in r.iter_content(chunk_size=1<<20):
                if chunk:
                    f.write(chunk)
    pdf_path = None
    with zipfile.ZipFile(local_zip, "r") as z:
        for name in z.namelist():
            if name.lower().endswith(".pdf"):
                z.extract(name, out_dir)
                # Return first pdf found
                pdf_path = os.path.join(out_dir, name)
                break
    if not pdf_path:
        raise RuntimeError(f"No PDF found in zip from {url}")
    return pdf_path

def pdf_to_html(pdf_path: str, work_dir: Optional[str]=None) -> str:
    # Prefer pandoc
    tmp_html = os.path.join(work_dir or tempfile.gettempdir(), os.path.basename(pdf_path) + ".html")
    try:
        subprocess.run(["pandoc", "-s", pdf_path, "-t", "html", "-o", tmp_html], check=True)
        with open(tmp_html, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        # Fallback: very rough text extraction via pdftotext if available
        try:
            txt_out = tmp_html.replace(".html", ".txt")
            subprocess.run(["pdftotext", pdf_path, txt_out], check=True)
            with open(txt_out, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            # Wrap plain text minimally
            html = "<html><body><pre>" + txt + "</pre></body></html>"
            return html
        except Exception:
            raise RuntimeError("Install pandoc or pdftotext for conversion")
    finally:
        try:
            if os.path.exists(tmp_html):
                os.remove(tmp_html)
        except Exception:
            pass

HEADING_TAGS = ["h1","h2","h3","h4","h5","h6"]

def parse_html_to_sections(html: str) -> List[Dict[str, Any]]:
    """
    Return a flat list of sections with heading level, title, path, and inner HTML.
    """
    soup = BeautifulSoup(html, "lxml")
    # Ensure headings exist: some PDFs convert differently
    nodes = []
    for tag in soup.find_all(HEADING_TAGS):
        nodes.append(tag)
    # If no headings found, try bold paragraphs as pseudo-headings (fallback)
    if not nodes:
        for b in soup.find_all("b"):
            nodes.append(b)

    sections = []
    for i, node in enumerate(nodes):
        level = int(node.name[1]) if node.name and node.name in HEADING_TAGS else 2
        title = node.get_text(" ", strip=True)
        # Grab content until next heading
        content_parts = []
        for sib in node.next_siblings:
            if getattr(sib, "name", None) in HEADING_TAGS:
                break
            content_parts.append(str(sib))
        inner_html = "".join(content_parts).strip()

        # Compute path by backtracking previous headings
        path_titles = [title]
        # Simple path building (can be improved)
        sections.append({
            "level": level,
            "title": title,
            "path": " / ".join(path_titles),
            "html": inner_html
        })
    return sections
