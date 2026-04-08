import zipfile
import os
import mimetypes
from email.message import EmailMessage
from email.utils import make_msgid
from bs4 import BeautifulSoup
import subprocess
import re

def load_from_zip(zip_filepath):
    """Read HTML and images from a ZIP file into memory."""
    html_content = None
    images = {}

    with zipfile.ZipFile(zip_filepath, 'r') as z:
        for file_info in z.infolist():
            if file_info.is_dir() or '__MACOSX' in file_info.filename:
                continue

            filename = os.path.basename(file_info.filename)
            file_data = z.read(file_info.filename)

            if filename.endswith(('.html', '.htm')):
                html_content = file_data.decode('utf-8')
            elif filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
                images[filename] = file_data

    return html_content, images


def load_from_folder(folder_path):
    """Read HTML and images from a folder into memory."""
    html_content = None
    images = {}

    for root, _dirs, files in os.walk(folder_path):
        # Skip macOS hidden files
        if '__MACOSX' in root:
            continue
        for filename in files:
            filepath = os.path.join(root, filename)
            if filename.endswith(('.html', '.htm')):
                with open(filepath, 'r', encoding='utf-8') as f:
                    html_content = f.read()
            elif filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
                with open(filepath, 'rb') as f:
                    images[filename] = f.read()

    return html_content, images


def create_outlook_eml(input_path, output_eml_path):
    msg = EmailMessage()
    msg['Subject'] = "Draft Email from HTML"

    # 1. Load files from ZIP or folder
    print(f"Reading {input_path}...")
    if zipfile.is_zipfile(input_path):
        html_content, images = load_from_zip(input_path)
    elif os.path.isdir(input_path):
        html_content, images = load_from_folder(input_path)
    else:
        print("Error: Path must be a ZIP file or a folder.")
        return

    if not html_content:
        print("Error: No HTML file found.")
        return

    # 2. Parse HTML and replace image sources with CID references
    soup = BeautifulSoup(html_content, 'html.parser')
    cid_map = {} # Maps original filename to generated CID

    def get_or_create_cid(img_filename):
        """Return existing CID for a filename or create a new one."""
        if img_filename not in cid_map:
            cid_map[img_filename] = make_msgid()[1:-1]
        return cid_map[img_filename]

    # 2a. Replace <img src="..."> tags
    for img_tag in soup.find_all('img'):
        src = img_tag.get('src')
        if not src:
            continue
        img_filename = os.path.basename(src)
        if img_filename in images:
            img_tag['src'] = f"cid:{get_or_create_cid(img_filename)}"

    # 2b. Replace background="..." HTML attributes (e.g. on <td>, <table>)
    for tag in soup.find_all(attrs={"background": True}):
        bg = tag['background']
        img_filename = os.path.basename(bg)
        if img_filename in images:
            tag['background'] = f"cid:{get_or_create_cid(img_filename)}"

    # 2c. Replace background-image: url(...) in inline styles
    for tag in soup.find_all(style=re.compile(r'url\(')):
        style = tag['style']
        def replace_bg_url(match):
            url = match.group(1).strip('\'"')
            img_filename = os.path.basename(url)
            if img_filename in images:
                return f"url('cid:{get_or_create_cid(img_filename)}')"
            return match.group(0)
        tag['style'] = re.sub(r'url\(([^)]+)\)', replace_bg_url, style)

    # Set the modified HTML as the email body
    modified_html = str(soup)
    msg.add_alternative(modified_html, subtype='html')

    # 3. Attach the images to the email payload using their CIDs
    for img_filename, cid in cid_map.items():
        img_data = images[img_filename]
        maintype, subtype = mimetypes.guess_type(img_filename)[0].split('/', 1)
        
        msg.get_payload()[0].add_related(
            img_data,
            maintype=maintype,
            subtype=subtype,
            cid=f"<{cid}>"
        )

    # 4. Save to an .eml file
    with open(output_eml_path, 'wb') as f:
        f.write(bytes(msg))
        
    print(f"Success! Created {output_eml_path}")
    print("Double-click the .eml file to open it in Outlook.")

def pick_input_path():
    """Open a native macOS Finder dialog to select a folder or ZIP file."""
    script = '''
        set chosenType to button returned of (display dialog "Select a folder or a ZIP file?" buttons {"Folder", "ZIP File", "Cancel"} default button "Folder")
        if chosenType is "Cancel" then
            return ""
        else if chosenType is "Folder" then
            set chosenPath to POSIX path of (choose folder with prompt "Select the folder containing your HTML and images")
        else
            set chosenPath to POSIX path of (choose file with prompt "Select a ZIP file" of type {"zip"})
        end if
        return chosenPath
    '''
    try:
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True, text=True
        )
        return result.stdout.strip()
    except Exception:
        return ""


# --- How to run the tool ---
if __name__ == "__main__":
    input_path = pick_input_path()

    if not input_path:
        print("No file or folder selected. Exiting.")
        exit(1)

    output_eml = input("Output .eml filename [ready_for_outlook.eml]: ").strip()
    if not output_eml:
        output_eml = "ready_for_outlook.eml"

    create_outlook_eml(input_path, output_eml)
