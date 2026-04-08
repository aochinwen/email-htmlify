# email-htmlify

Converts an HTML email template (with images) packaged in a ZIP into an Outlook-compatible `.eml` file using CID-embedded images.

## Why `.eml`?

- **Base64 images** are blocked by Outlook Desktop (broken icons).
- **CID (Content-ID)** is the gold standard for Outlook, but requires a proper multi-part MIME message.
- Double-clicking the generated `.eml` file opens it natively in Outlook as a draft, images perfectly embedded, ready to send.

## Prerequisites

### Install Python

- **macOS:** Python 3 comes pre-installed on recent versions. Verify with:
  ```bash
  python3 --version
  ```
  If not installed, use [Homebrew](https://brew.sh):
  ```bash
  brew install python
  ```

- **Windows:** Download from [python.org](https://www.python.org/downloads/) and run the installer. **Check "Add Python to PATH"** during installation.

### Create a virtual environment

```bash
python3 -m venv venv
```

Activate it:

- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate
  ```

## Install dependencies

```bash
pip install -r requirements.txt
```

## Usage

1. Prepare either:
   - A **folder** containing one `.html`/`.htm` file and its images (`.png`, `.jpg`, `.jpeg`, `.gif`)
   - A **ZIP file** containing the same

2. Run the script:

```bash
python htmlify.py
```

3. When prompted, enter the path to your folder or ZIP file, then choose an output filename (or press Enter for the default `ready_for_outlook.eml`).

4. Double-click the `.eml` file to open it in Outlook as a draft.

## How it works

1. Reads the ZIP into memory (no temp files).
2. Parses HTML with BeautifulSoup to find all `<img src="...">` tags.
3. Generates a unique CID for each image and rewrites the `src` attributes.
4. Builds a `multipart/related` MIME email with the images attached inline.
5. Writes the result as an `.eml` file.
